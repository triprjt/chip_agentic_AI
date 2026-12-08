# LangGraph PDF agents with Phoenix

Two simple workflows use an OpenAI model:

- `agent.py`: read the entire PDF and put its text in the model's prompt.
- `keyword_agent.py`: read the PDF, find up to three pages matching the question's words, and send those pages to the model.

Both use a local Phoenix dashboard to inspect graph runs, spans, and token usage. `.env` sets `PHOENIX_PROJECT_NAME` and the base `PHOENIX_COLLECTOR_ENDPOINT`; change these if your local setup differs.

## Setup

```bash
uv sync
# If you do not already have .env, create it and add your OpenAI API key:
cp -n .env.example .env
```

Edit `PDF_PATH` and `QUESTION` at the top of `agent.py`. The keyword agent uses the same values. The PDF needs extractable text. An OpenAI model call incurs provider charges.

## Start Phoenix

In one terminal, from this folder:

```bash
PHOENIX_ALLOW_EXTERNAL_RESOURCES=false PHOENIX_DISABLE_AGENT_ASSISTANT=true PHOENIX_ENABLE_MCP_SERVER=false uv run phoenix serve
```

Keep the terminal open and visit [http://localhost:6006](http://localhost:6006). No Phoenix account or API key is needed for the default local server. The flags disable optional assistant and external integrations, which otherwise delayed startup on this machine; tracing remains available.

## Run an agent

In another terminal, from the same folder:

```bash
uv run python agent.py
uv run python keyword_agent.py
```

In Phoenix, open the **langgraph-rag** project and select a trace. Expand the graph and model spans to see node activity, input/output, latency, and token usage when provided by OpenAI. The keyword workflow also has a `search_pages` span. If no pages match, it does not call the model.

`tracing.py` initializes the Phoenix exporter before the graph and model are created. Traces can include the PDF text and question; Phoenix stores them on your machine by default. Keep the local dashboard and its data private. Existing cloud tracing settings are overridden off for these scripts. Restart the agents after changing their code or `.env`.

The LangChain instrumentor records the OpenAI call. The direct OpenAI SDK instrumentor is installed but disabled here to avoid duplicate model spans and token counts; enable it if you add direct OpenAI SDK calls and manage overlapping instrumentation. The Google GenAI instrumentor is installed for future direct Gemini SDK calls.

## Compare token usage for different questions

Edit `PDF_PATH` in `agent.py` and the `QUESTIONS` list in `compare_questions.py`. With Phoenix running, execute:

```bash
uv run python compare_questions.py
```

Each question triggers one OpenAI call with the full PDF text, and the terminal prints the answers and a token comparison table. Input tokens include the PDF text, system instructions, and question; output tokens are the model's response. The PDF is sent again for each question: this script does not maintain chat history. Counts come from the model response and may be unavailable if the provider does not report them.

In Phoenix, open `langgraph-rag`, click **Traces**, and select the newest run. Expand the `ChatOpenAI` span to see its token counts and prompt. For another question, return to **Traces** and select its run. Older test runs may contain duplicate model spans from earlier instrumentation; compare new runs after this setup. The **Metrics** tab provides aggregate monitoring.

## Visual chat

Start Phoenix as above, then in another terminal run:

```bash
uv run streamlit run app.py --server.address 127.0.0.1 --server.port 8505
```

Open [http://localhost:8505](http://localhost:8505), enter the path to a text-based PDF on the machine running the app, and ask questions. The screen shows the workflow, answers, and token usage. Earlier questions and answers are included in later requests for follow-ups; changing the PDF path, replacing the file, or clearing the conversation starts over. Each request sends the full PDF and conversation to OpenAI, so input tokens can increase. Open Phoenix to inspect each trace; it records document text and conversation content.
