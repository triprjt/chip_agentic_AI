# chip_agentic_AI

Employee policy assistant. The model calls tools in a loop until it can answer.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Put your key in `.env`.

## Run

```bash
python agent.py
python evals.py
```
