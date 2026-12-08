"""A simple keyword-search RAG graph for one PDF."""
import re

from tracing import tracer, tracer_provider

from langgraph.graph import END, START, StateGraph
from pypdf import PdfReader

from agent import AgentInput, PDF_PATH, QUESTION, ask_openai


class State(AgentInput):
    pages: list[dict]
    pdf_text: str
    answer: str
    usage: dict


def read_pdf(state: State):
    """Read each PDF page separately, so we can search them."""
    reader = PdfReader(state["pdf_path"])
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if not text.strip():
            raise ValueError(f"Page {number} has no readable text; it may need OCR.")
        pages.append({"number": number, "text": text})
    if not pages:
        raise ValueError("The PDF has no pages.")
    return {"pages": pages}


@tracer.chain
def search_pages(state: State):
    """Pick up to three pages with the most matching question words."""
    stop_words = set("a an and are as at by did do for from how in is of on or the to was what when where which who why with".split())
    words = set(re.findall(r"[a-z0-9]+", state["question"].lower())) - stop_words
    matches = []
    for page in state["pages"]:
        page_words = set(re.findall(r"[a-z0-9]+", page["text"].lower()))
        score = len(words & page_words)
        if score:
            matches.append((score, page))
    matches.sort(key=lambda match: (-match[0], match[1]["number"]))
    context = "\n\n".join(f"Page {page['number']}:\n{page['text']}" for _, page in matches[:3])
    if not context:
        return {"pdf_text": "", "answer": "I don't know: no pages matched the question keywords."}
    return {"pdf_text": context}


def next_step(state: State):
    return "ask_openai" if state["pdf_text"] else END


builder = StateGraph(State, input_schema=AgentInput)
builder.add_node("read_pdf", read_pdf)
builder.add_node("search_pages", search_pages)
builder.add_node("ask_openai", ask_openai)
builder.add_edge(START, "read_pdf")
builder.add_edge("read_pdf", "search_pages")
builder.add_conditional_edges("search_pages", next_step, ["ask_openai", END])
builder.add_edge("ask_openai", END)
agent = builder.compile()


if __name__ == "__main__":
    try:
        result = agent.invoke({"pdf_path": str(PDF_PATH), "question": QUESTION})
        print(result["answer"])
    finally:
        tracer_provider.force_flush()
