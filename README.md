# Project Setup

## Prerequisites
- [uv](https://docs.astral.sh/uv/)

## 1. Setup

Run the following command to grant execution permissions to both scripts and execute the setup:

```bash
chmod +x setup.sh && chmod +x evaluate.sh && ./setup.sh
```

This will:
- Make `setup.sh` and `evaluate.sh` executable.
- Install dependencies using `uv sync`.
- Generate `.env` from `.env.example` if it doesn't already exist.

*Note: make sure to populate the `.env` file first*
## 2. Run Evaluation

After setup is complete, run:

```bash
./evaluate.sh
```

This will execute the evaluation script.

## Decision Log

- **What I built first:** The happy path — a working information extraction pipeline using structured LLM output.
- **Biggest tradeoff:** Kept error handling simple, relying on structured output validation and a limited retry mechanism (2 attempts) instead of implementing more elaborate recovery strategies.
- **AI tools – helped:** Accelerated development and helped explore implementation approaches.
- **AI tools – fell short:** Often too verbose and made too many assumptions. Writing the code directly was sometimes faster than explaining every constraint through prompts, given the limited time box.
- **What to improve:** The fallback mechanism to handle persistent parsing and validation failures more gracefully.