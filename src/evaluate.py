"""Run the extractor on every note, check the results, log latency and cost.

Usage:
    python evaluate.py

Environment variables (all optional):
    FILE_PATH             clinical notes JSON
    REPORT_PATH           where to write the report
    PRICE_INPUT_PER_1M    USD per 1M input tokens for your model
    PRICE_OUTPUT_PER_1M   USD per 1M output tokens for your model
"""

import asyncio
import json
import logging
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback

from llm import create_info_extractor
from loader import load_model, read_file
from schema import Output

logger = logging.getLogger("evaluate")

FIELDS = {
    "symptoms",
    "medications",
    "allergies_or_warnings",
    "follow_up_actions",
    "uncertainty_flags",
}
MEDICATION_FIELDS = {"name", "dose", "status"}
STATUSES = {"active", "stopped", "prescribed", "uncertain"}
MUST_FLAG = {"note_03", "note_04", "note_05"}  # named in the task

NUMBER = r"\d+(?:[.,]\d+)*"


# ---------- text helpers ----------


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def is_grounded(value: str, source: str) -> bool:
    """True if `value` occurs in `source`, ignoring case, spacing and , vs .

    Number boundaries are enforced, so "5 mg" does not match inside "25 mg"
    or "2,5 mg".
    """
    tokens = re.findall(rf"{NUMBER}|[^\W\d_]+|[^\w\s]", normalize(value))
    if not tokens:
        return False

    # "2.5" and "2,5" are the same number.
    pattern = r"\s*".join(re.sub(r"\\\.|,", "[.,]", re.escape(t)) for t in tokens)
    if tokens[0][0].isdigit():
        pattern = r"(?<!\d)(?<!\d[.,])" + pattern
    else:
        pattern = r"(?<![^\W\d_])" + pattern
    if tokens[-1][-1].isdigit():
        pattern += r"(?![.,]?\d)"
    else:
        pattern += r"(?![^\W\d_])"

    return re.search(pattern, normalize(source)) is not None


def numbers_in(text: str) -> set[str]:
    return {n.replace(",", ".") for n in re.findall(NUMBER, text)}


def same_medication(a: str, b: str) -> bool:
    a, b = normalize(a), normalize(b)
    return a in b or b in a


# ---------- checks: each returns a list of problems (empty = pass) ----------


def check_schema(note, pred) -> list[str]:
    problems = []
    try:
        Output.model_validate_json(json.dumps(pred), strict=True)
    except ValueError as e:
        problems.append(f"pydantic: {e}")

    if set(pred) != FIELDS:
        problems.append(f"top-level keys differ: {sorted(set(pred) ^ FIELDS)}")

    for med in pred.get("medications", []):
        if set(med) != MEDICATION_FIELDS:
            problems.append(f"medication keys wrong: {sorted(med)}")
        if med.get("status") not in STATUSES:
            problems.append(f"invalid status: {med.get('status')!r}")
    return problems


def check_medication_names_grounded(note, pred) -> list[str]:
    return [
        f"medication not in note: {m['name']!r}"
        for m in pred["medications"]
        if not is_grounded(m["name"], note.text)
    ]


def check_doses_grounded(note, pred) -> list[str]:
    return [
        f"dose not in note: {m['name']} -> {m['dose']!r}"
        for m in pred["medications"]
        if m["dose"] is not None and not is_grounded(m["dose"], note.text)
    ]


def check_no_invented_numbers(note, pred) -> list[str]:
    """Catches invented dates, durations and measurements in free-text fields."""
    allowed = numbers_in(note.text)
    problems = []
    for field in sorted(FIELDS - {"medications"}):
        for item in pred[field]:
            invented = numbers_in(item) - allowed
            if invented:
                problems.append(f"{field}: {sorted(invented)} not in note ({item!r})")
    return problems


def check_incomplete_medications_flagged(note, pred) -> list[str]:
    flags = normalize(" ".join(pred["uncertainty_flags"]))
    problems = []
    for med in pred["medications"]:
        incomplete = med["dose"] is None or med["status"] == "uncertain"
        words = normalize(med["name"]).split()
        if incomplete and (not words or words[0] not in flags):
            problems.append(f"{med['name']!r} is incomplete but no flag names it")
    return problems


def check_required_uncertainty(note, pred) -> list[str]:
    if note.id in MUST_FLAG and not pred["uncertainty_flags"]:
        return ["uncertainty_flags is empty"]
    return []


CHECKS = {
    "schema_valid": check_schema,
    "medication_names_grounded": check_medication_names_grounded,
    "doses_grounded": check_doses_grounded,
    "no_invented_numbers": check_no_invented_numbers,
    "incomplete_medications_flagged": check_incomplete_medications_flagged,
    "required_uncertainty": check_required_uncertainty,
}


def run_checks(note, pred: dict) -> dict[str, list[str]]:
    results = {}
    for name, check in CHECKS.items():
        try:
            results[name] = check(note, pred)
        except (KeyError, TypeError, AttributeError) as e:
            # Malformed output should fail the check, not crash the run.
            results[name] = [f"could not evaluate: {e!r}"]
    return results


# ---------- latency and cost ----------


def estimate_cost(input_tokens: int, output_tokens: int) -> float | None:
    price_in = os.getenv("PRICE_INPUT_PER_1M")
    price_out = os.getenv("PRICE_OUTPUT_PER_1M")
    if price_in is None or price_out is None:
        return None
    total = input_tokens * float(price_in) + output_tokens * float(price_out)
    return total / 1_000_000


async def evaluate_note(extract_info, note) -> dict:
    pred, error = None, None

    # The callback also counts tokens spent on retried attempts.
    with get_usage_metadata_callback() as usage:
        start = time.perf_counter()
        try:
            info = await extract_info(note)
            pred = info.model_dump(mode="json")
        except Exception as e:  # one failed note must not stop the run
            error = f"{type(e).__name__}: {e}"
        latency = time.perf_counter() - start

    calls = usage.usage_metadata.values()
    input_tokens = sum(u["input_tokens"] for u in calls) if calls else None
    output_tokens = sum(u["output_tokens"] for u in calls) if calls else None
    cost = estimate_cost(input_tokens, output_tokens) if calls else None

    if pred is None:
        checks = {name: ["extraction failed"] for name in CHECKS}
    else:
        checks = run_checks(note, pred)

    return {
        "id": note.id,
        "latency_s": round(latency, 3),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
        "error": error,
        "checks": checks,
        "output": pred,
    }


def log_result(result: dict) -> None:
    cost = result["estimated_cost_usd"]
    logger.info(
        "%s | latency=%.2fs | tokens in=%s out=%s | cost=%s",
        result["id"],
        result["latency_s"],
        result["input_tokens"],
        result["output_tokens"],
        "n/a" if cost is None else f"${cost:.6f}",
    )
    if result["error"]:
        logger.error("  %s", result["error"])
    for name, problems in result["checks"].items():
        logger.info("  %s %s", "FAIL" if problems else "PASS", name)
        for problem in problems:
            logger.info("       - %s", problem)


async def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # Keep HTTP client request logs out of the report.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    notes_path = Path(os.getenv("FILE_PATH", "../data/clinical_notes.json"))
    report_path = Path(os.getenv("REPORT_PATH", "eval_report.json"))

    extract_info = create_info_extractor(load_model())

    results = []
    for note in read_file(notes_path):
        result = await evaluate_note(extract_info, note)
        log_result(result)
        results.append(result)

    if not results:
        logger.error("No notes found in %s", notes_path)
        return 1

    outcomes = [not p for r in results for p in r["checks"].values()]
    costs = [r["estimated_cost_usd"] for r in results]
    summary = {
        "notes": len(results),
        "checks_passed": sum(outcomes),
        "checks_total": len(outcomes),
        "avg_latency_s": round(sum(r["latency_s"] for r in results) / len(results), 3),
        "total_estimated_cost_usd": None if None in costs else sum(costs),
    }

    report_path.write_text(
        json.dumps(
            {"summary": summary, "notes": results}, indent=2, ensure_ascii=False
        ),
        encoding="utf-8",
    )
    logger.info("\nSummary: %s", json.dumps(summary))
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
