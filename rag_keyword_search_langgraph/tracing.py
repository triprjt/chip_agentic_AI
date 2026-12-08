"""Configure local Phoenix tracing before importing LangGraph or the model."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
# Reuse the previously configured OpenAI key, without copying it to this folder.
if not os.getenv("OPENAI_API_KEY"):
    load_dotenv(ROOT.parent / "langgraph-pdf-agent" / ".env")

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

from phoenix.otel import register
from openinference.instrumentation.openai import OpenAIInstrumentor

# Use a separate project so these experiments are easy to find.
tracer_provider = register(
    project_name=os.getenv("PHOENIX_PROJECT_NAME", "langgraph-keyword-search"),
    endpoint=os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006").rstrip("/") + "/v1/traces",
    auto_instrument=True,
)
OpenAIInstrumentor().uninstrument()  # ChatOpenAI already records the model call.
