import os

from openai import OpenAI
from dotenv import load_dotenv
from openinference.instrumentation.openai import OpenAIInstrumentor
from phoenix.otel import register

load_dotenv(override=True)

endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006").rstrip("/")
tracer_provider = register(
    project_name=os.getenv("PHOENIX_PROJECT_NAME", "flight-booking"),
    endpoint=f"{endpoint}/v1/traces",
    batch=True,
)
OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)

client = OpenAI()