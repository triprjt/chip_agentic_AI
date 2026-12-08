"""A small visual chat interface for the PDF graph."""
from pathlib import Path

import streamlit as st

from agent import agent, tracer_provider

st.set_page_config(page_title="PDF agent", page_icon="📄", layout="wide")
st.title("Chat with a PDF")
st.caption("Enter a PDF path, ask questions, and inspect each run in Phoenix.")

if "turns" not in st.session_state:
    st.session_state.turns = []

with st.sidebar:
    st.subheader("Document")
    path_text = st.text_input("PDF path", placeholder="/Users/yourname/Documents/report.pdf")
    st.caption("Enter a path on the computer running this app. The PDF needs extractable text.")
    if st.button("Clear conversation"):
        st.session_state.turns = []
        st.rerun()
    st.link_button("Open Phoenix traces", "http://localhost:6006")

st.subheader("Workflow")
st.graphviz_chart('''digraph {
    rankdir=LR;
    node [shape=box, style="rounded,filled", fillcolor="#e9f2fc", color="#88aaca"];
    input [label="PDF path + question"];
    read [label="Read PDF"];
    model [label="Ask OpenAI"];
    answer [label="Answer + tokens"];
    input -> read -> model -> answer;
}''')

# Changing the file, or replacing it at the same path, starts a new conversation.
pdf_path = None
identity = None
if path_text.strip():
    try:
        candidate = Path(path_text.strip()).expanduser().resolve()
        if candidate.suffix.lower() != ".pdf":
            st.error("Enter the path to a PDF file ending in .pdf.")
        elif not candidate.is_file():
            st.error("PDF not found. Check the path and try again.")
        else:
            info = candidate.stat()
            pdf_path = candidate
            identity = (str(candidate), info.st_size, info.st_mtime_ns)
    except (OSError, ValueError) as exc:
        st.error(f"Cannot access the PDF: {exc}")

if st.session_state.get("document_identity") != identity:
    st.session_state.document_identity = identity
    st.session_state.turns = []

st.subheader("Conversation")
for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.write(turn["answer"])
        usage = turn.get("usage", {})
        st.caption(f"Input tokens: {usage.get('input_tokens', 'unavailable')} · Output tokens: {usage.get('output_tokens', 'unavailable')}")

question = st.chat_input("Ask about the PDF", disabled=pdf_path is None)
if not path_text.strip():
    st.info("Enter a PDF path in the sidebar to start.")

if question and pdf_path is not None:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Reading the PDF and asking the model..."):
                result = agent.invoke({
                    "pdf_path": str(pdf_path),
                    "question": question,
                    "history": [
                        {"question": turn["question"], "answer": turn["answer"]}
                        for turn in st.session_state.turns
                    ],
                })
                tracer_provider.force_flush()
            answer = result["answer"]
            usage = result.get("usage", {})
            st.write(answer)
            st.caption(f"Input tokens: {usage.get('input_tokens', 'unavailable')} · Output tokens: {usage.get('output_tokens', 'unavailable')}")
            st.session_state.turns.append({"question": question, "answer": answer, "usage": usage})
        except Exception as exc:
            tracer_provider.force_flush()
            st.error(f"Could not answer the question: {exc}")
