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