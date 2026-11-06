"""Step 3: label the true bug lines of every failing LLM program.

For each failing program (from data/evaluated/*.jsonl), find the smallest
test verified fix using passing programs for the same problem (cv/label.py),
then rerun the tests on the normalized buggy code to record per test traces
with the normalized line numbers.

Output:
  data/labeled/bugs.jsonl       one record per failing program with category,
                                bug lines, fixed code and fault localization
  data/labeled/traces.pkl.gz    per test (passed, output, lines) for each record

Categories:
  localized   minimal fix touches 1 to 5 lines  (the localization benchmark)
  rewrite     minimal fix needs more than 5 lines, or no nearby fix exists
  unparsable  code does not parse or crashed the runner

Usage: python scripts/label.py [--workers 2] [--limit N]
"""
import argparse
import gzip
import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import canonical_program, load_problems  # noqa: E402
from cv.fl import rank_lines, rank_of  # noqa: E402
from cv.label import MAX_BUG_LINES, find_minimal_fix, normalize  # noqa: E402
from cv.sandbox import run_tests  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVAL, OUT = ROOT / "data" / "evaluated", ROOT / "data" / "labeled"
PROBLEMS = None
PASSING = None


def init(passing):
    global PROBLEMS, PASSING
    PROBLEMS, PASSING = load_problems(), passing


def label_one(row):
    p = PROBLEMS[row["task_id"]]
    rec = {k: row[k] for k in ("task_id", "model", "sample") if k in row}
    buggy = normalize(row["code"])
    if buggy is None:
        return {**rec, "category": "unparsable"}, None
    res = run_tests(p, buggy, per_test_timeout=1)
    if res["status"] != "fail":  # normalization changed behavior or runner crashed
        return {**rec, "category": "unparsable", "note": res["status"]}, None

    def passes(code):
        return run_tests(p, code, per_test_timeout=1, stop_on_fail=True)["passed"]

    fix = find_minimal_fix(buggy, PASSING[row["task_id"]], passes)
    ranking = rank_lines(buggy, res["tests"])
    rec.update({"code": buggy, "n_tests": res["n_tests"], "n_failed": res["n_failed"],
                "n_lines": len(buggy.splitlines()),
                "ochiai": [[ln, round(s, 4)] for ln, s, _ in ranking]})
    if fix is None or len(fix["bug_lines"]) > MAX_BUG_LINES:
        rec["category"] = "rewrite"
        if fix:
            rec["n_bug_lines"] = len(fix["bug_lines"])
    else:
        rec.update({"category": "localized", "bug_lines": fix["bug_lines"],
                    "n_bug_lines": len(fix["bug_lines"]), "fixed_code": fix["fixed_code"],
                    "edit_kind": fix["edit_kind"], "n_hunks": fix["n_hunks"],
                    "rank_ochiai": rank_of(ranking, fix["bug_lines"])})
    trace = [(t["passed"], t.get("out"), tuple(t["lines"]), bool(t.get("skipped")))
             for t in res["tests"]]
    return rec, trace


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    problems = load_problems()
    rows = [json.loads(line) for f in sorted(EVAL.glob("*.jsonl")) for line in open(f)]

    passing = defaultdict(set)
    for tid, p in problems.items():
        passing[tid].add(normalize(canonical_program(p)))
    for r in rows:
        if r["status"] == "pass":
            passing[r["task_id"]].add(normalize(r["code"]))
    failing = [r for r in rows if r["status"] == "fail"]
    if a.limit:
        failing = failing[: a.limit]
    print(f"{len(rows)} programs, {len(failing)} failing to label", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    t0, recs, traces = time.time(), [], {}
    with ProcessPoolExecutor(a.workers, initializer=init, initargs=(dict(passing),)) as ex:
        for i, (rec, tr) in enumerate(ex.map(label_one, failing, chunksize=2), 1):
            recs.append(rec)
            if tr is not None:
                traces[(rec["task_id"], rec["model"], rec["sample"])] = tr
            if i % 200 == 0:
                print(f"  {i}/{len(failing)}  {time.time()-t0:.0f}s", flush=True)
    with open(OUT / "bugs.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    with gzip.open(OUT / "traces.pkl.gz", "wb") as f:
        pickle.dump(traces, f)

    cats = Counter(r["category"] for r in recs)
    print(f"\ncategories: {dict(cats)}")
    loc = [r for r in recs if r["category"] == "localized"]
    if loc:
        print("bug size:", dict(sorted(Counter(r["n_bug_lines"] for r in loc).items())))
        print("edit kind:", dict(Counter(r["edit_kind"] for r in loc).most_common(6)))
        n = len(loc)
        ranks = [r["rank_ochiai"] or 10**6 for r in loc]
        for k in (1, 3, 5):
            print(f"Ochiai Top{k}: {100*sum(x <= k for x in ranks)/n:.1f}%")


if __name__ == "__main__":
    main()
