"""Evaluate the report's labeled pages and publish scores to Phoenix.

This is a retrieval-only benchmark: it does not call an answer model or score
answer correctness. See README for metric definitions and label limitations.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import struct
import sys
import time

import httpx
from phoenix.client import Client
from phoenix.otel import register

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent
sys.path.insert(0, str(LAB / 'rag-retrieval-common'))
from workflows import search_pages
from core import (DIMENSIONS, EMBEDDING_MODEL, OpenAIEmbeddings, chunk_pages,
                  load_strategy, read_pages, vector_store)

DATASET = 'pwc-semiconductor-2026-candidate-golden-v1'
PDF = LAB / 'data/datasheets/semiconductor_report/pwc-semiconductor-and-beyond-2026-full-report.pdf'
PROJECTS = {'full': 'full_pdf', 'keyword': 'keyword_pdf', 'bm25': 'bm25_pdf',
            'semantic': 'semantic_pdf', 'hybrid': 'hybrid_pdf'}


def scores(ranked_pages, relevant, k):
    """Page labels apply to retrieved units; duplicates count for precision/rank.

    Recall counts distinct labeled pages. Unlabeled pages are treated as non-relevant
    for these candidate-label metrics, although the labels are not exhaustive.
    """
    target = set(relevant)
    hits = [page in target for page in ranked_pages[:k]]
    matched = set(ranked_pages[:k]) & target
    return {
        'labeled_page_precision_at_k': sum(hits) / k,
        'labeled_page_recall_at_k': len(matched) / len(target),
        'labeled_page_reciprocal_rank': next((1 / i for i, hit in enumerate(hits, 1) if hit), 0.0),
        'labeled_page_hit_at_k': float(bool(matched)),
    }


def semantic_from_vector(db, chunks, vector, count):
    rows = db.execute('SELECT chunk_id, distance FROM vectors WHERE embedding MATCH ? AND k = ? ORDER BY distance',
                      (struct.pack(f'{DIMENSIONS}f', *vector), min(count, len(chunks)))).fetchall()
    by_id = {c['id']: c for c in chunks}
    return [{**by_id[idx], 'score': 1 - dist} for idx, dist in rows]


def fused(lexical, semantic, k):
    merged = {}
    for ranking in (lexical, semantic):
        for rank, chunk in enumerate(ranking, 1):
            entry = merged.setdefault(chunk['id'], {**chunk, 'score': 0.0})
            entry['score'] += 1 / (60 + rank)
    return sorted(merged.values(), key=lambda x: (-x['score'], x['id']))[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=0, help='Evaluate only the first N questions (0 means all).')
    parser.add_argument('--top-k', type=int, default=3)
    parser.add_argument('--chunk-size', type=int, default=1000)
    parser.add_argument('--overlap', type=int, default=200)
    args = parser.parse_args()
    if args.limit < 0 or not 1 <= args.top_k <= 20:
        parser.error('limit must be nonnegative; top-k must be between 1 and 20')
    endpoint = os.getenv('PHOENIX_COLLECTOR_ENDPOINT', 'http://localhost:6006').rstrip('/')
    client = Client(base_url=endpoint)
    if any(item['name'] == DATASET for item in client.datasets.list()):
        dataset = client.datasets.get_dataset(dataset=DATASET)
    else:
        path = LAB / 'data/evaluations/pwc_semiconductor_2026_golden_dataset.json'
        rows = json.loads(path.read_text())
        dataset = client.datasets.create_dataset(
            name=DATASET,
            examples=[{'input': {'question': row['question']},
                       'output': {'expected_answer': row['expected_answer'], 'relevant_pages': row['relevant_pages']},
                       'metadata': {'label_status': 'candidate; page labels not exhaustive', 'source_pdf': PDF.name}}
                      for row in rows],
            dataset_description='Candidate questions; page relevance labels are supporting, not exhaustive.', timeout=60)
    examples = dataset.examples[:args.limit or None]
    pages = read_pages(PDF)
    chunks = chunk_pages(pages, args.chunk_size, args.overlap)
    print(f'Loaded {len(examples)} questions, {len(pages)} pages, {len(chunks)} chunks.', flush=True)
    print('Preparing vector index and query embeddings; this uses the OpenAI embedding API.', flush=True)
    db = vector_store(PDF, chunks)
    query_vectors = OpenAIEmbeddings(model=EMBEDDING_MODEL).embed_documents([x['input']['question'] for x in examples])
    bm25 = load_strategy('bm25')
    experiments = {}
    providers = {}
    for mode, project in PROJECTS.items():
        exp = client.experiments.create(dataset_id=dataset.id, dataset_version_id=dataset.version_id,
             experiment_name=f'{project} retrieval k={args.top_k}' + (f' smoke n={args.limit}' if args.limit else ''),
             experiment_description='Retrieval only; candidate page labels are not exhaustive. No answer model is evaluated.',
             experiment_metadata={'workflow': mode, 'top_k': args.top_k, 'chunk_size': args.chunk_size,
                                  'overlap': args.overlap, 'question_count': len(examples)})
        experiments[mode] = exp['id']
        providers[mode] = register(project_name=project, endpoint=endpoint + '/v1/traces',
                                   set_global_tracer_provider=False, auto_instrument=False, verbose=False)
        print(f'{project}: experiment {exp["id"]}', flush=True)
    try:
        for idx, (example, vector) in enumerate(zip(examples, query_vectors, strict=True), 1):
            question = example['input']['question']
            relevant = example['output']['relevant_pages']
            for mode, project in PROJECTS.items():
                start_time = datetime.now(timezone.utc)
                start = time.perf_counter()
                provider = providers[mode]
                tracer = provider.get_tracer('retrieval-evaluation')
                with tracer.start_as_current_span(f'{mode}_retrieval_evaluation') as span:
                    span.set_attribute('input.value', question)
                    span.set_attribute('metadata', json.dumps({'dataset': DATASET, 'top_k': args.top_k,
                         'chunk_size': args.chunk_size, 'overlap': args.overlap, 'labeled_pages': relevant}))
                    if mode == 'full':
                        ranking = pages
                    elif mode == 'keyword':
                        ranking = search_pages({'question': question, 'pages': pages, 'top_k': args.top_k})['matches']
                    elif mode == 'bm25':
                        ranking = bm25.retrieve(PDF, chunks, question, args.top_k)
                    elif mode == 'semantic':
                        ranking = semantic_from_vector(db, chunks, vector, args.top_k)
                    else:
                        depth = min(len(chunks), max(20, args.top_k))
                        ranking = fused(bm25.retrieve(PDF, chunks, question, depth),
                                        semantic_from_vector(db, chunks, vector, depth), args.top_k)
                    ranked_pages = [c['page'] for c in ranking]
                    if mode == 'full':
                        # Full context has no retrieval ranking; report coverage only.
                        metrics = {'labeled_page_coverage': len(set(ranked_pages) & set(relevant)) / len(set(relevant))}
                    else:
                        metrics = scores(ranked_pages, relevant, args.top_k)
                    output = {'ranked_pages': ranked_pages, 'labeled_pages': relevant,
                              'retrieved_units': [{'page': c['page'], 'id': c.get('id'), 'score': c.get('score')} for c in ranking],
                              'retrieval_seconds': time.perf_counter() - start, 'metrics': metrics}
                    span.set_attribute('output.value', json.dumps(output))
                    ctx = span.get_span_context()
                    trace_id, span_id = f'{ctx.trace_id:032x}', f'{ctx.span_id:016x}'
                provider.force_flush()
                run = client.experiments.log_run(experiment_id=experiments[mode], dataset_example_id=example['node_id'],
                    output=output, start_time=start_time, end_time=datetime.now(timezone.utc), trace_id=trace_id)
                for name, value in metrics.items():
                    explanation = 'Candidate page labels are incomplete; scores may penalize other relevant pages.'
                    client.experiments.log_evaluation(experiment_run_id=run['id'], name=name, score=value, explanation=explanation)
                    # Phoenix ingests traces asynchronously; the span can take a moment to appear.
                    for attempt in range(20):
                        try:
                            client.spans.add_span_annotation(span_id=span_id, annotation_name=name, annotator_kind='CODE',
                                                             score=value, explanation=explanation, sync=True)
                            break
                        except httpx.HTTPStatusError as exc:
                            if exc.response.status_code != 404 or attempt == 19:
                                raise
                            time.sleep(0.25)
            if idx % 10 == 0 or idx == len(examples):
                print(f'Evaluated {idx}/{len(examples)} questions across five workflows.', flush=True)
    finally:
        db.close()
        for provider in providers.values():
            provider.shutdown()
    print('Done. Open Datasets & Experiments in Phoenix, or the individual agent project traces.', flush=True)


if __name__ == '__main__':
    main()
