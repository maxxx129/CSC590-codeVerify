"""Baseline: ask an LLM directly which lines are buggy.

Runs on a fixed random sample of localized bugs (same sample for every model,
so results are comparable) and reports Top 1/3/5. Lines the model does not
list are treated as ranked after all listed lines (worst case).

Writes data/results/llm_baseline_<model>.jsonl and prints a summary. Resumes
if interrupted.

Usage:
  export ANTHROPIC_API_KEY=...
  python scripts/llm_baseline.py --model anthropic:claude-haiku-5-5 --n 300
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import load_problems, select_inputs  # noqa: E402
from cv.fl import executable_lines  # noqa: E402
from cv.llm_localize import LLMLocalizer  # noqa: E402
from cv.sandbox import expected_outputs, run_tests  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def failures_for(problem, code, limit=3):
    inputs = select_inputs(problem)
    expected = expected_outputs(problem, inputs)
    res = run_tests(problem, code, per_test_timeout=1)
    out = []
    for inp, exp, t in zip(inputs, expected, res["tests"]):
        if not t["passed"] and not t.get("skipped"):
            out.append({"input": repr(inp)[:200], "expected": repr(exp)[:200],
                        "got": t.get("got") or t["error"]})
        if len(out) >= limit:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url")
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args()

    bugs = [json.loads(l) for l in open(ROOT / "data" / "labeled" / "bugs.jsonl")]
    bugs = [b for b in bugs if b["category"] == "localized"]
    random.Random(0).shuffle(bugs)
    bugs = bugs[: a.n]
    problems = load_problems()
    loc = LLMLocalizer(a.model, base_url=a.base_url)

    out = ROOT / "data" / "results" / f"llm_baseline_{a.model.replace(':', '__').replace('/', '_')}.jsonl"
    done = {}
    if out.exists():
        for l in open(out):
            r = json.loads(l)
            done[r["pid"]] = r
    with open(out, "a") as f:
        for i, b in enumerate(bugs, 1):
            pid = f"{b['model']}|{b['task_id']}|{b['sample']}"
            if pid in done:
                continue
            fails = failures_for(problems[b["task_id"]], b["code"])
            try:
                lines, raw = loc.localize(b["code"], fails)
            except Exception as e:  # noqa: BLE001
                print(f"  {pid}: {type(e).__name__}, skipped")
                continue
            cands = executable_lines(b["code"])
            listed = [l for l in lines if l in cands]
            ranks = [listed.index(l) + 1 for l in b["bug_lines"] if l in listed]
            rank = min(ranks) if ranks else len(cands)  # unlisted: worst case
            r = {"pid": pid, "predicted": lines, "bug_lines": b["bug_lines"], "rank": rank,
                 "n": len(cands), "raw": raw}
            done[pid] = r
            f.write(json.dumps(r) + "\n")
            f.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(bugs)}")
    rs = list(done.values())
    n = len(rs)
    for k in (1, 3, 5):
        print(f"Top{k}: {100 * sum(r['rank'] <= k for r in rs) / n:.1f}%")
    print(f"EXAM: {100 * sum(r['rank'] / r['n'] for r in rs) / n:.1f}%  (n={n})")


if __name__ == "__main__":
    main()
