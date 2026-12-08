"""Run one workflow in its own process so Phoenix receives the right project."""
import contextlib
import json
import os
from pathlib import Path
import sys

PROJECTS = {
    'full': 'full_pdf', 'keyword': 'keyword_pdf', 'bm25': 'bm25_pdf',
    'semantic': 'semantic_pdf', 'hybrid': 'hybrid_pdf',
}


def main():
    request = json.load(sys.stdin)
    mode = request['mode']
    os.environ['PHOENIX_PROJECT_NAME'] = PROJECTS[mode]
    # Instrumentation may print configuration information; keep stdout JSON-only.
    with contextlib.redirect_stdout(sys.stderr):
        from workflows import run_workflow, tracer_provider
        if mode in ('full', 'keyword'):
            result = run_workflow(mode, request['pdf_path'], request['question'], request['history'], request['top_k'])
        else:
            sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'rag-retrieval-common'))
            from core import run
            result = run(mode, request['pdf_path'], request['question'], request['top_k'],
                         request['history'], request['chunk_size'], request['overlap'])
        tracer_provider.force_flush()
    json.dump(result, sys.stdout)


if __name__ == '__main__':
    main()
