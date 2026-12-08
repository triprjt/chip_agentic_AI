# chip_agentic_AI

## Agents

- Employee policy assistant — OpenAI. Files in the repo root.
- Weather agent — OpenAI. `weather_agent_openai`
- Flight booking agent — OpenAI. `flight_booking_openai`
- Flight booking agent — LangGraph. `flight_booking_langgraph`
- Flight booking agent — LangChain. `flight_booking_langchain`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Put your key in `.env`. Each agent folder has its own `env.example`. Copy that to `.env` inside the folder before running it.

## Run

Employee policy assistant:

```bash
python agent.py
python evals.py
```

Weather agent:

```bash
cd weather_agent_openai
uv sync
uv run python main.py "What is the weather in Bengaluru, India?"
```

Flight booking agent, OpenAI:

```bash
cd flight_booking_openai
pip install openai python-dotenv arize-phoenix-otel openinference-instrumentation-openai streamlit
python main.py
```

Flight booking agent, LangGraph:

```bash
cd flight_booking_langgraph
pip install openai python-dotenv langgraph arize-phoenix-otel openinference-instrumentation-openai streamlit
python graph.py
```

Flight booking agent, LangChain:

```bash
cd flight_booking_langchain
pip install -r requirements.txt
uvicorn api:app --reload
```
