# PDF keyword-search lab

Compare five LangGraph workflows on the same PDF and question:

- **Full PDF context**: read every page, then send all text to OpenAI.
- **Keyword search**: rank pages by the number of distinct question words they contain, then send up to three matches. If none match, the workflow stops without an OpenAI call.

- **BM25**: rank chunks using lexical BM25 scoring.
- **Semantic retrieval**: search chunk embeddings in a local SQLite vector database.
- **Hybrid RAG**: combine BM25 and semantic rankings using reciprocal rank fusion.

Each workflow runs in a separate process so Phoenix can assign traces to the corresponding project; process startup contributes to total elapsed time.

The app displays each answer, selected pages, matched words, token usage, cache reads when reported, and latency. The keyword step uses only the latest question; follow-ups like “What about that?” may not match. It is simple word matching, not BM25 or semantic search.

## Setup

```bash
uv sync
```

The app loads `OPENAI_API_KEY` and model settings from this folder's `.env`, if present. If the key is not set, it loads the existing `../langgraph-pdf-agent/.env` without copying it. To configure this folder separately, copy `.env.example` to `.env` only when it doesn't already exist, and set the OpenAI key.

## Run

Start Phoenix in a separate terminal for this project, in its own terminal:

```bash
PHOENIX_PORT=6006 PHOENIX_GRPC_PORT=4318 PHOENIX_WORKING_DIR="$PWD/.phoenix" PHOENIX_ALLOW_EXTERNAL_RESOURCES=false PHOENIX_DISABLE_AGENT_ASSISTANT=true PHOENIX_ENABLE_MCP_SERVER=false uv run phoenix serve
```

Then start the app:

```bash
uv run streamlit run app.py --server.address 127.0.0.1 --server.port 8506
```

Open http://localhost:8506, enter a PDF path on this computer, choose a workflow, and ask a question. Select **Compare both** for the original two workflows or **Compare all five** to run all approaches on the same question. Semantic and hybrid retrieval use OpenAI embeddings; the first run builds a local vector index and incurs embedding charges. Each successful model call uses the OpenAI API and can incur charges; Compare all five can make five answer calls. Conversation histories are isolated by workflow and retrieval settings; changing the PDF clears the conversation.

Open http://localhost:6006 and select the workflow project (`full_pdf`, `keyword_pdf`, `bm25_pdf`, `semantic_pdf`, or `hybrid_pdf`) to inspect its traces. The keyword trace contains `search_pages`. Traces include the PDF content and questions. Model tokens and latency do not establish answer correctness; inspect the selected page text and citations. Provider prompt caching can influence cost and latency, so compare cache reads too.

PDFs must contain extractable text; scanned or image-only pages need OCR first. The full-context workflow sends the whole PDF and history, which must fit the model's context window. Documents are read on each question; there is no persistent index.

Use one Phoenix server on port 6006 for the lab projects. When run from this folder, the command above stores Phoenix data in `.phoenix/`. Set `PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006` in `.env`.

BM25, semantic, and hybrid use the same page-aware chunks (default 1,000 characters with 200 overlap). Configure these in the sidebar. Top-k counts chunks for these three approaches and pages for keyword search. The full-PDF and keyword baselines retain their original page-based behavior. Semantic indexes rebuild when the chunking changes.

To run the six chunking experiments from the screenshot, select **Compare BM25 chunking experiments** and ask a question. The six independent runs use the same top-k and question without conversation history. They may make up to six answer-model calls. Individual workflows use the **Enable chunking** toggle and preset or custom sizes; with chunking off, each whole page is one retrieval unit. Changes apply to the next question and prior results remain visible. Chunk sizes are measured in characters, not tokens.

## Evaluate the report dataset in Phoenix

The 104-question candidate dataset is available in Phoenix under **Datasets & Experiments** as `pwc-semiconductor-2026-candidate-golden-v1`. To run the retrieval-only benchmark from this folder:

```bash
uv run python evaluate_retrieval.py
```

This creates one Phoenix experiment and individual scored traces in each of `full_pdf`, `keyword_pdf`, `bm25_pdf`, `semantic_pdf`, and `hybrid_pdf`. Open the dataset's experiments to compare results, or open a project and select a `*_retrieval_evaluation` trace to see its annotations. `--limit 1` runs a small check. Use `--top-k`, `--chunk-size`, and `--overlap` to configure the benchmark. It indexes the PDF and embeds questions with OpenAI; these embedding calls incur API charges. Query vectors are shared by semantic and hybrid comparisons. The index is cached; indexing and query embedding times are not included in retrieval timing.

The benchmark reports labeled-page precision@k (relevant retrieved units / k, including repeated chunks), recall@k (distinct labeled pages found / labeled pages), reciprocal rank (rank of first labeled page, zero when absent in the top k), and hit@k. Phoenix can average reciprocal rank across examples to obtain MRR@k. Full context is unranked, so it reports labeled-page coverage rather than ranked metrics. Unlabeled pages are treated as non-relevant for these provisional scores, but the dataset's page labels are supporting examples and are not exhaustive. Consequently, these scores can understate true relevance; review labels before drawing conclusions.

This benchmark performs retrieval only. It does not generate answers or calculate answer correctness, faithfulness, generation latency, token usage, or cost. Those require separate answer runs and evaluators. Experiment runs start with no conversation history.
