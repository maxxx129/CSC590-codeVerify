"""End to end analysis of one program: the code path the demo and CLI use.

analyze(task_id, code, mode) runs the program on the problem's inputs,
computes every signal, scores each line with the trained ranker, and returns
a ranked list with the evidence behind each line.

mode "oracle"       uses the benchmark's expected outputs (tests available)
mode "oracle_free"  uses only other generated solutions for the same problem
                    as a pseudo oracle (the realistic setting)
"""
import gzip
import json
import pickle
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from .data import load_problems, select_inputs
from .features import program_rows, pseudo_oracle
from .label import normalize
from .sandbox import expected_outputs, run_tests
from .static import analyze as static_analyze

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"


@lru_cache(maxsize=1)
def problems():
    return load_problems()


@lru_cache(maxsize=1)
def pool():
    """task -> list of (normalized code, outputs) for every evaluated program."""
    out = defaultdict(list)
    for ev in sorted((D / "evaluated").glob("*.jsonl")):
        tr_file = D / "traces" / (ev.stem + ".pkl.gz")
        if not tr_file.exists():
            continue
        with gzip.open(tr_file) as f:
            traces = pickle.load(f)
        for line in open(ev):
            r = json.loads(line)
            tr = traces.get((r["task_id"], r["sample"]))
            if tr is not None:
                out[r["task_id"]].append((normalize(r["code"]) or "", [t[1] for t in tr]))
    return out


@lru_cache(maxsize=2)
def ranker(mode):
    import lightgbm as lgb
    name = "ranker_oracle" if mode == "oracle" else "ranker_oracle_free"
    booster = lgb.Booster(model_file=str(D / "models" / f"{name}.txt"))
    feats = json.load(open(D / "models" / f"{name}.features.json"))
    return booster, feats


def analyze(task_id, code, mode="oracle_free"):
    p = problems()[task_id]
    norm = normalize(code)
    if norm is None:
        return {"error": "The code does not parse as Python."}
    res = run_tests(p, norm, per_test_timeout=1)
    if res["status"] == "crashed":
        return {"error": "The program crashed the test runner (too slow or too much memory)."}
    tests = [(t["passed"], t.get("out"), tuple(t["lines"]), bool(t.get("skipped")))
             for t in res["tests"]]

    others = [(c, o) for c, o in pool()[task_id] if c != norm and len(o) == len(tests)]
    pool_outs = [o for _, o in others]
    inputs = select_inputs(p)

    if mode == "oracle":
        failing = [i for i, t in enumerate(res["tests"]) if not t["passed"] and not t.get("skipped")]
        expected = expected_outputs(p, inputs)
        failures = [{"input": repr(inputs[i])[:200], "expected": repr(expected[i])[:200],
                     "got": res["tests"][i].get("got") or res["tests"][i]["error"]}
                    for i in failing[:5]]
        wrong = bool(failing)
    else:
        maj, share = pseudo_oracle(pool_outs) if pool_outs else ([], [])
        failing = [i for i, t in enumerate(tests) if i < len(maj) and t[1] != maj[i]]
        failures = [{"input": repr(inputs[i])[:200], "expected": f"{maj[i]} (majority of "
                     f"{len(pool_outs)} other solutions, {round(100 * share[i])}% agree)",
                     "got": tests[i][1]} for i in failing[:5]]
        wrong = bool(failing)

    summary = {"task_id": task_id, "mode": mode, "code": norm, "n_tests": len(tests),
               "n_failing": len(failing), "failures": failures, "n_pool": len(pool_outs)}
    if not wrong:
        summary["verdict"] = ("passes all tests" if mode == "oracle" else
                              "agrees with the majority of other solutions on every input")
        summary["lines"] = []
        return summary

    static = static_analyze([norm])[0]
    rec = {"code": norm, "task_id": task_id, "model": "user", "sample": 0}
    rows = program_rows(rec, tests, pool_outs, [c for c, _ in others], static)
    booster, feats = ranker(mode)
    import pandas as pd
    X = pd.DataFrame(rows)
    scores = booster.predict(X[feats])
    lines = norm.splitlines()
    ranked = sorted(zip(rows, scores), key=lambda rs: -rs[1])
    summary["verdict"] = "likely buggy"
    summary["lines"] = [{
        "line": r["line"], "text": lines[r["line"] - 1], "score": float(s),
        "evidence": {
            "failing tests covering it": f"{100 * r['sbfl_ef_ratio' if mode == 'oracle' else 'pseudo_ef_ratio']:.0f}%",
            "passing tests covering it": f"{100 * r['sbfl_ep_ratio' if mode == 'oracle' else 'pseudo_ep_ratio']:.0f}%",
            "other solutions with this exact line": f"{100 * r['cons_line_frac']:.0f}%",
            "static analysis warnings": int(r["stat_pylint"] + r["stat_mypy"] + r["stat_bandit"]),
        }} for r, s in ranked]
    summary["static_codes"] = {ln: d["codes"] for ln, d in static.items()}
    return summary
