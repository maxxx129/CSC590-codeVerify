"""Step 2: run every generated solution against HumanEval+ tests.

Reads data/generations/*.jsonl, writes data/evaluated/<model>.jsonl with
pass/fail, failing test details, and per line SBFL scores for each failing
program. Prints pass rates per model (base tests vs base+plus tests, which
shows how many bugs only the extra edge cases catch).

Usage: python scripts/evaluate.py [--workers 4]
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import full_program, load_problems, select_inputs  # noqa: E402
from cv.fl import rank_lines  # noqa: E402
from cv.sandbox import run_tests  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEN, OUT = ROOT / "data" / "generations", ROOT / "data" / "evaluated"
PROBLEMS = None


def init():
    global PROBLEMS
    PROBLEMS = load_problems()


def evaluate(row):
    p = PROBLEMS[row["task_id"]]
    code = full_program(p, row["completion"])
    try:
        compile(code, "<solution>", "exec")
    except SyntaxError as e:
        return {**row, "code": code, "status": "syntax_error", "error": str(e)}
    res = run_tests(p, code)
    n_base = len(p["base_input"])
    out = {**row, "code": code, "status": res["status"],
           "n_tests": res.get("n_tests"), "n_failed": res.get("n_failed"),
           "base_passed": bool(res["tests"]) and all(t["passed"] for t in res["tests"][:n_base])}
    if res["status"] == "fail":
        out["ochiai"] = [[ln, round(s, 4)] for ln, s, _ in rank_lines(code, res["tests"])]
        out["failing_examples"] = [
            {"input": repr(inp)[:300], "error": t["error"], "got": t.get("got")}
            for inp, t in zip(select_inputs(p), res["tests"])
            if not t["passed"]][:5]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for gen_file in sorted(GEN.glob("*.jsonl")):
        rows = [json.loads(line) for line in open(gen_file)]
        with ProcessPoolExecutor(a.workers, initializer=init) as ex:
            results = list(ex.map(evaluate, rows))
        with open(OUT / gen_file.name, "w") as f:
            for r in results:
                f.write(json.dumps(r) + "\n")
        n = len(results)
        ok = sum(r["status"] == "pass" for r in results)
        base = sum(r.get("base_passed", False) for r in results)
        print(f"{gen_file.stem}: {n} samples | pass base tests {100*base/n:.1f}% | "
              f"pass base+plus {100*ok/n:.1f}% | failing programs {n-ok}")


if __name__ == "__main__":
    main()
