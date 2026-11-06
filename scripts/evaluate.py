"""Step 2: run every generated solution against HumanEval+ tests.

Reads data/generations/*.jsonl and writes, per model:
  data/evaluated/<model>.jsonl     pass or fail, failing examples, Ochiai ranking
  data/traces/<model>.pkl.gz       every test's pass/fail, output and executed
                                   lines, used later by labeling, differential
                                   testing and feature extraction

Already evaluated models are skipped unless --force is given.

Usage: python scripts/evaluate.py [--workers 2] [--only starcoder] [--force]
"""
import argparse
import gzip
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import full_program, load_problems, select_inputs  # noqa: E402
from cv.fl import rank_lines  # noqa: E402
from cv.sandbox import run_tests  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEN, OUT, TRACES = ROOT / "data" / "generations", ROOT / "data" / "evaluated", ROOT / "data" / "traces"
PROBLEMS = None


def init():
    global PROBLEMS
    PROBLEMS = load_problems()


def evaluate(row):
    p = PROBLEMS[row["task_id"]]
    code = full_program(p, row["completion"])
    base = {k: v for k, v in row.items() if k != "raw"}
    try:
        compile(code, "<solution>", "exec")
    except (SyntaxError, ValueError) as e:
        return {**base, "code": code, "status": "syntax_error", "error": str(e)}, None
    res = run_tests(p, code, per_test_timeout=1)
    n_base = len(p["base_input"])
    out = {**base, "code": code, "status": res["status"],
           "n_tests": res.get("n_tests"), "n_failed": res.get("n_failed"),
           "base_passed": bool(res["tests"]) and all(t["passed"] for t in res["tests"][:n_base])}
    if res["status"] == "fail":
        out["ochiai"] = [[ln, round(s, 4)] for ln, s, _ in rank_lines(code, res["tests"])]
        out["failing_examples"] = [
            {"input": repr(inp)[:300], "error": t["error"], "got": t.get("got")}
            for inp, t in zip(select_inputs(p), res["tests"]) if not t["passed"]][:5]
    trace = [(t["passed"], t.get("out"), tuple(t["lines"]), bool(t.get("skipped")))
             for t in res["tests"]]
    return out, trace


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--only", help="substring of the model file name")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    TRACES.mkdir(parents=True, exist_ok=True)
    for gen_file in sorted(GEN.glob("*.jsonl")):
        if a.only and a.only not in gen_file.name:
            continue
        out_file = OUT / gen_file.name
        if out_file.exists() and not a.force:
            print(f"{gen_file.stem}: already evaluated, skipping")
            continue
        t0 = time.time()
        rows = [json.loads(line) for line in open(gen_file)]
        results, traces = [], {}
        with ProcessPoolExecutor(a.workers, initializer=init) as ex:
            for r, tr in ex.map(evaluate, rows, chunksize=4):
                results.append(r)
                if tr is not None:
                    traces[(r["task_id"], r["sample"])] = tr
        with open(out_file, "w") as f:
            for r in results:
                f.write(json.dumps(r) + "\n")
        with gzip.open(TRACES / (gen_file.stem + ".pkl.gz"), "wb") as f:
            pickle.dump(traces, f)
        n = len(results)
        ok = sum(r["status"] == "pass" for r in results)
        base = sum(r.get("base_passed", False) for r in results)
        print(f"{gen_file.stem}: {n} programs | pass base tests {100*base/n:.1f}% | "
              f"pass base+plus {100*ok/n:.1f}% | failing {n-ok} | {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
