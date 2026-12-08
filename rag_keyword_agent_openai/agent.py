"""Rank documents by keyword overlap, then answer from the best matches."""
import re
import time

from langsmith import traceable
from generation import generate

STOP_WORDS = set(
    "a an and are as at be by can did do does for from how in is it of on or "
    "should that the their this to was what when where which who why with you your".split()
)


def tokens(text):
    """Lowercase words and remove common words that add little to the search."""
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return [word for word in words if word not in STOP_WORDS]


@traceable
def keyword_search(question, docs, top_k=3):
    """Score each document by the number of distinct question words it contains."""
    if top_k < 1:
        raise ValueError("top_k must be positive")

    question_words = set(tokens(question))
    matches = []
    for doc in docs:
        matched_words = sorted(question_words & set(tokens(doc["text"])))
        if matched_words:
            matches.append({**doc, "score": len(matched_words), "matched_terms": matched_words})

    matches.sort(key=lambda doc: (-doc["score"], doc["id"]))
    return matches[:top_k]


@traceable
def run(question, docs, model, client, max_input_tokens, top_k=3):
    start = time.perf_counter()
    passages = keyword_search(question, docs, top_k)
    result = {
        "passages": passages,
        "retrieval_ms": round((time.perf_counter() - start) * 1000, 2),
    }
    if not passages:
        result.update(
            answer="I don't know: keyword search found no matching documents.",
            usage=None,
            prompt=None,
            status="ok",
        )
        return result

    start = time.perf_counter()
    result.update(generate(question, passages, model, client, max_input_tokens))
    result["generation_ms"] = round((time.perf_counter() - start) * 1000, 2)
    result["status"] = "ok"
    return result
