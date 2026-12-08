"""Compare five PDF workflows on the same question."""
import json
import os
import subprocess
from pathlib import Path
import sys
import time

import streamlit as st

LABELS = {
    'full': 'Full PDF context',
    'keyword': 'Keyword search',
    'bm25': 'BM25',
    'semantic': 'Semantic retrieval',
    'hybrid': 'Hybrid RAG',
}
OPTIONS = [*LABELS.values(), 'Compare both', 'Compare all five', 'Compare BM25 chunking experiments']
PRESETS = {
    'Small: 250 / 0': (250, 0),
    'Medium: 500 / 0': (500, 0),
    'Large: 1,000 / 0': (1000, 0),
    'Large with overlap: 1,000 / 200': (1000, 200),
    'Very large: 2,000 / 400': (2000, 400),
}

st.set_page_config(page_title='PDF RAG comparison lab', page_icon='🔎', layout='wide')
st.title('PDF RAG comparison lab')
st.caption('Compare full-document context and four retrieval approaches on the same PDF.')

if 'turns' not in st.session_state:
    st.session_state.turns = []

with st.sidebar:
    st.subheader('Document')
    path_text = st.text_input('PDF path', placeholder='/Users/yourname/Documents/report.pdf')
    mode = st.selectbox('Workflow', OPTIONS)
    top_k = st.number_input('Maximum results', min_value=1, max_value=20, value=3,
                            help='Maximum pages or chunks retrieved for each workflow.')
    st.subheader('Chunking experiment')
    chunking = st.toggle('Enable chunking', value=True,
                         help='Turn off to retrieve whole pages for BM25, semantic and hybrid.')
    if chunking:
        preset = st.selectbox('Chunk size / overlap (characters)', [*PRESETS, 'Custom'], index=3)
        if preset == 'Custom':
            chunk_size = st.number_input('Chunk size (characters)', min_value=50, max_value=8000, value=1000, step=50)
            overlap = st.number_input('Chunk overlap (characters)', min_value=0, max_value=int(chunk_size) - 1,
                                      value=min(200, int(chunk_size) - 1), step=10)
        else:
            chunk_size, overlap = PRESETS[preset]
        st.caption(f'Chunking on: {chunk_size} characters, {overlap} overlap.')
    else:
        chunk_size, overlap = None, 0
        st.caption('Chunking off: each entire PDF page is a retrieval unit.')
    st.caption('Full PDF and keyword search always use pages. Settings apply to the next query.')
    if st.button('Clear conversation'):
        st.session_state.turns = []
        st.rerun()
    st.link_button('Open Phoenix', os.getenv('PHOENIX_COLLECTOR_ENDPOINT', 'http://localhost:6006'))
    st.caption('Phoenix has a separate project for each workflow: full_pdf, keyword_pdf, bm25_pdf, semantic_pdf, and hybrid_pdf.')
    st.caption('Semantic and hybrid search use OpenAI embeddings and a local vector index.')

if mode == 'Compare all five':
    choices = list(LABELS)
elif mode == 'Compare BM25 chunking experiments':
    choices = ['bm25']
elif mode == 'Compare both':
    choices = ['full', 'keyword']
else:
    choices = [next(key for key, label in LABELS.items() if label == mode)]

st.subheader('Workflow')
nodes = ['read [label="Read PDF"];', 'model [label="Ask OpenAI"];']
for name in choices:
    nodes.append(f'{name} [label="{LABELS[name]}"];')
    nodes.append(f'read -> {name} -> model;')
st.graphviz_chart('digraph { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#e9f2fc", color="#88aaca"]; ' + ' '.join(nodes) + ' }')

pdf_path = None
identity = None
if path_text.strip():
    try:
        candidate = Path(path_text.strip()).expanduser().resolve()
        if candidate.suffix.lower() != '.pdf':
            st.error('Enter a file ending in .pdf.')
        elif not candidate.is_file():
            st.error('PDF not found. Check the path.')
        else:
            info = candidate.stat()
            pdf_path = candidate
            identity = (str(candidate), info.st_size, info.st_mtime_ns)
    except (OSError, ValueError) as exc:
        st.error(f'Cannot access the PDF: {exc}')

if st.session_state.get('identity') != identity:
    st.session_state.identity = identity
    st.session_state.turns = []


def display_result(label, result):
    st.markdown(f'**{label}**')
    if result.get('configuration'):
        st.caption(result['configuration'])
    if result.get('error'):
        st.error(result['error'])
        return
    st.write(result['answer'])
    usage = result.get('usage', {})
    workflow = result.get('workflow', 'full' if label == LABELS['full'] else 'keyword')
    pages = result.get('pages', []) if workflow == 'full' else result.get('matches', [])
    called = workflow == 'full' or bool(pages)
    if called:
        cache = (usage.get('input_token_details') or {}).get('cache_read')
        unit = "Pages" if workflow in ("full", "keyword") or result.get("page_level") else "Chunks"
        details = f"{unit}: {len(pages)} · Input tokens: {usage.get('input_tokens', 'unavailable')} · Output tokens: {usage.get('output_tokens', 'unavailable')} · Cache read: {cache if cache is not None else 'unavailable'} · Total: {result['elapsed']:.2f}s"
        if 'retrieval_seconds' in result:
            details += f" · Retrieval: {result['retrieval_seconds']:.2f}s · Generation: {result['generation_seconds']:.2f}s"
        st.caption(details)
    else:
        st.caption(f"Pages: 0 · No model call · Total: {result['elapsed']:.2f}s")
    if workflow != 'full' and pages:
        with st.expander('Ranked pages and context sent to the model'):
            for page in pages:
                score = page.get('score', 0)
                extra = f" · matched: {', '.join(page['matched_words'])}" if page.get('matched_words') else ''
                chunk_info = f" · chunk {page['id']} · characters {page['start']}–{page['end']}" if 'id' in page and not result.get('page_level') else ''
                st.write(f"Page {page['page']}{chunk_info} · score {score:.4f}{extra}")
                st.text(page['text'])


st.subheader('Conversation')
for turn in st.session_state.turns:
    with st.chat_message('user'):
        st.write(turn['question'])
    with st.chat_message('assistant'):
        for label, result in turn['results'].items():
            display_result(label, result)

question = st.chat_input('Ask about the PDF', disabled=pdf_path is None)
if not path_text.strip():
    st.info('Enter a PDF path in the sidebar to start.')

if question and pdf_path:
    with st.chat_message('user'):
        st.write(question)
    results = {}
    if mode == 'Compare BM25 chunking experiments':
        experiments = [('bm25', 'BM25 · Whole page', None, 0)] + [
            ('bm25', f'BM25 · {name}', size, overlap_value)
            for name, (size, overlap_value) in PRESETS.items()
        ]
        st.caption('Six independent runs use the same question and top-k; conversation history is excluded.')
    else:
        experiments = [(choice, LABELS[choice], chunk_size, overlap) for choice in choices]
    with st.chat_message('assistant'):
        for choice, label, run_size, run_overlap in experiments:
            # Keep conversation history isolated by workflow and retrieval settings.
            history_key = (choice, int(top_k), run_size if choice not in ('full', 'keyword') else None,
                           int(run_overlap) if choice not in ('full', 'keyword') else 0)
            history = [] if mode == 'Compare BM25 chunking experiments' else [
                {'question': turn['question'], 'answer': turn['results'][label]['answer']}
                for turn in st.session_state.turns
                if turn.get('history_keys', {}).get(label) == history_key
                and label in turn['results'] and not turn['results'][label].get('error')
                and (choice == 'full' or turn['results'][label].get('matches'))
            ]
            start = time.perf_counter()
            if choice == 'full':
                configuration = 'Whole PDF context'
            elif choice == 'keyword':
                configuration = f'Page-level keyword search · top {int(top_k)}'
            elif run_size is None:
                configuration = f'Whole-page retrieval · top {int(top_k)}'
            else:
                configuration = f'Chunk size {run_size} characters · overlap {run_overlap} characters · top {int(top_k)}'
            try:
                with st.spinner(f'Running {label}...'):
                    request = {'mode': choice, 'pdf_path': str(pdf_path), 'question': question,
                               'history': history, 'top_k': int(top_k), 'chunk_size': run_size, 'overlap': int(run_overlap)}
                    process = subprocess.run([sys.executable, str(Path(__file__).with_name('workflow_runner.py'))],
                                             input=json.dumps(request), text=True, capture_output=True)
                    if process.returncode:
                        raise RuntimeError(process.stderr.strip() or 'Workflow process failed.')
                    result = json.loads(process.stdout)
                result['elapsed'] = time.perf_counter() - start
            except Exception as exc:
                result = {'error': f'{type(exc).__name__}: {exc}'}
            result.update({'workflow': choice, 'page_level': run_size is None,
                           'configuration': configuration})
            results[label] = result
            display_result(label, result)
    # Six-way experiment results are independent and are never reused as history.
    keys = {} if mode == 'Compare BM25 chunking experiments' else {
        label: (choice, int(top_k), size if choice not in ('full', 'keyword') else None,
                int(ov) if choice not in ('full', 'keyword') else 0)
        for choice, label, size, ov in experiments
    }
    st.session_state.turns.append({'question': question, 'results': results, 'history_keys': keys})
