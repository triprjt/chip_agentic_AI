"""Send local graph and model traces to Phoenix."""
import os
from pathlib import Path

from dotenv import load_dotenv
from phoenix.otel import register
from openinference.instrumentation.openai import OpenAIInstrumentor

load_dotenv(Path(__file__).resolve().parent / ".env")
# Keep any previously configured cloud tracing switched off for this project.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

tracer_provider = register(
    project_name=os.getenv("PHOENIX_PROJECT_NAME", "langgraph-rag"),
    endpoint=os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006").rstrip("/") + "/v1/traces",
    auto_instrument=True,
)
# ChatOpenAI already creates an LLM span; avoid a second nested OpenAI SDK span.
OpenAIInstrumentor().uninstrument()

tracer = tracer_provider.get_tracer(__name__)
