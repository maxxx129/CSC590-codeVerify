"""Experiment 0: how well does plain SBFL localize injected bugs?

For every HumanEval+ problem, inject a few single line bugs into the correct
solution, keep the ones the tests catch, and record where the true bug line
lands in each formula's ranking. Output: data/results/mutant_baseline.jsonl
plus a printed summary (Top1 / Top3 / Top5 and mean rank).

Usage: python scripts/mutant_baseline.py [--per-problem 3] [--limit 164]
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import load_problems, canonical_program  # noqa: E402
from cv.fl import FORMULAS, rank_lines, rank_of  # noqa: E402
from cv.mutate import mutants  # noqa: E402
from cv.sandbox import run_tests  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "results"


def one_problem(args):
    problem, per_problem = args
    rows = []
    try:
        muts = mutants(canonical_program(problem), problem["entry_point"], n=per_problem * 3)
    except Exception as e:  # noqa: BLE001
        return [{"task_id": problem["task_id"], "skipped": str(e)}]
    for m in muts:
        res = run_tests(problem, m["code"])
        if res["status"] != "fail" or not m["bug_lines"]:
            continue  # equivalent mutant (tests pass) or crashed run
        row = {"task_id": problem["task_id"], "kind": m["kind"], "bug_lines": m["bug_lines"],
               "n_tests": res["n_tests"], "n_failed": res["n_failed"]}
        for name in FORMULAS:
            row[f"rank_{name}"] = rank_of(rank_lines(m["code"], res["tests"], name), m["bug_lines"])
        row["n_exec_lines"] = len(rank_lines(m["code"], res["tests"]))
        rows.append(row)
        if len(rows) >= per_problem:
            break
    return rows


def summarize(rows):
    rows = [r for r in rows if "skipped" not in r]
    print(f"\n{len(rows)} detected mutants across {len({r['task_id'] for r in rows})} problems")
    print(f"{'formula':<10}{'Top1':>8}{'Top3':>8}{'Top5':>8}{'mean rank':>11}")
    for name in FORMULAS:
        ranks = [r[f"rank_{name}"] for r in rows if r[f"rank_{name}"]]
        n = len(rows)
        top = lambda k: 100 * sum(x <= k for x in ranks) / n  # noqa: E731
        print(f"{name:<10}{top(1):>7.1f}%{top(3):>7.1f}%{top(5):>7.1f}%{sum(ranks)/len(ranks):>11.2f}")
    print("\nby bug kind (ochiai Top1):")
    kinds = sorted({r["kind"] for r in rows})
    for k in kinds:
        sub = [r for r in rows if r["kind"] == k]
        t1 = 100 * sum(r["rank_ochiai"] == 1 for r in sub) / len(sub)
        print(f"  {k:<12} n={len(sub):<4} Top1={t1:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-problem", type=int, default=3)
    ap.add_argument("--limit", type=int, default=164)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    problems = list(load_problems().values())[: a.limit]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(one_problem, [(p, a.per_problem) for p in problems]):
            rows.extend(r)
    with open(OUT / "mutant_baseline.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summarize(rows)


if __name__ == "__main__":
    main()
