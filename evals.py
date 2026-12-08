import json
from pathlib import Path

from agent import run_agent

cases = json.loads(Path(__file__).with_name("golden_dataset.json").read_text())
failed = 0

for case in cases:
    answer = run_agent(case["question"])
    ok = case["expect"].lower() in answer.lower()
    failed += not ok
    print("pass" if ok else "fail", case["question"])
    print(answer)

raise SystemExit(1 if failed else 0)
