"""Answer by passing all selected documents to the shared generator."""
import time

from langsmith import traceable
from generation import generate


@traceable
def run(question, docs, model, client, max_input_tokens, top_k=3):
    # Full context needs no search: all documents are sent to the model.
    start = time.perf_counter()
    selected = docs
    retrieval_ms = round((time.perf_counter() - start) * 1000, 2)

    start = time.perf_counter()
    answer = generate(question, selected, model, client, max_input_tokens)
    return {
        "passages": selected,
        "retrieval_ms": retrieval_ms,
        "generation_ms": round((time.perf_counter() - start) * 1000, 2),
        **answer,
        "status": "ok",
    }
