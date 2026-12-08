# Weather agent

The OpenAI Python SDK chooses when to call `get_weather`, which fetches current conditions from Open-Meteo. The result is sent back to the model to produce the answer.

## Run the app

```bash
cd weather_agent_openai
uv sync
uv run streamlit run app.py --server.address 127.0.0.1 --server.port 8511
```

Open http://localhost:8511. Set `OPENAI_API_KEY` in `.env` or your environment; copy `.env.example` if needed. `OPENAI_MODEL` defaults to `gpt-4.1-mini`. OpenAI API calls can incur charges. Open-Meteo provides current weather, rather than a multi-day forecast in this example.

## Phoenix

With Phoenix running at http://localhost:6006, open the **weather-agent** project to inspect the `weather_agent` trace, OpenAI response spans and the `get_weather` tool span. Set `PHOENIX_COLLECTOR_ENDPOINT` and `PHOENIX_PROJECT_NAME` in `.env` to change the server or project. Traces include questions, model responses and weather results.

## Terminal

```bash
uv run python main.py "What is the weather in Bengaluru, India?"
```

Omit the question to enter it interactively. Each request is independent. Include a country or region to distinguish cities with the same name.
