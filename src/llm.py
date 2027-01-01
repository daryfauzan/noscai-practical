from typing import Any

from langchain.chat_models import BaseChatModel
from langchain.messages import HumanMessage, SystemMessage
from langchain_core.language_models import LanguageModelInput
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import ValidationError

from error import OutputParsingError
from prompt import INSTRUCTION
from schema import Note, Output

MAX_ATTEMPTS = 2


def unwrap(result: dict[str, Any]) -> Output:
    error = result["parsing_error"]
    parsed = result["parsed"]

    if error is not None or parsed is None:
        raise OutputParsingError(error, result["raw"]) from error

    return parsed


def create_info_extractor(model: BaseChatModel):
    llm = model.with_structured_output(
        Output,
        strict=True,
        include_raw=True,
    )

    chain: Runnable[LanguageModelInput, Output] = (
        llm | RunnableLambda(unwrap)  # ty: ignore[unsupported-operator]
    ).with_retry(
        retry_if_exception_type=(OutputParsingError, ValidationError),
        stop_after_attempt=MAX_ATTEMPTS,
    )

    async def extract_info(payload: Note) -> Output:
        messages = [
            SystemMessage(content=INSTRUCTION.format(language=payload.language)),
            HumanMessage(content=payload.text),
        ]

        result = await chain.ainvoke(messages)
        return result

    return extract_info
