"""Build inputs for two LLM experiments on the benchmark programs.

1. CodeVerify evidence (data/results/llm_evidence.jsonl), all oracle free:
     * inputs where the program disagrees with the majority of the other
       generated solutions (no expected outputs are used)
     * a line by line trace of variable values on one of those inputs
     * lines that few or none of the other solutions contain
     * the ranker's five most suspicious lines, from out of fold predictions
       (the ranker never trained on the same problem)
   The pool of other solutions excludes any program containing the fix that
   produced the label ("leave fix out"), so the evidence cannot leak the label.

2. Renamed code (data/results/llm_renamed.jsonl): every function, parameter
   and local variable renamed (f1, a1, v1, ...) and the function name replaced
   in the docstring, keeping the same line numbers. If the LLM does much worse
   on renamed code, part of its accuracy came from recognizing well known
   HumanEval solutions rather than from reasoning.

Needs the labels, traces and features the prompts were built from (see --frozen).

Usage: python scripts/build_evidence.py [--frozen DIR]
"""
import argparse
import ast
import builtins
import gzip
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cv.data import load_problems, select_inputs  # noqa: E402
from cv.features import FEATURE_GROUPS  # noqa: E402
from cv.fl import executable_lines  # noqa: E402
from cv.label import normalize  # noqa: E402
from cv.sandbox import trace_values  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
RES = D / "results"


# ---------------------------------------------------------------- renaming
class Renamer(ast.NodeTransformer):
    """Rename every name the program binds itself; leave builtins, imports,
    attributes and keyword argument names alone."""

    def __init__(self, bound, mapping):
        self.bound, self.map = bound, mapping

    def visit_FunctionDef(self, node):
        node.name = self.map.get(node.name, node.name)
        self.generic_visit(node)
        return node

    def visit_arg(self, node):
        node.arg = self.map.get(node.arg, node.arg)
        return node

    def visit_Name(self, node):
        if node.id in self.bound:
            node.id = self.map[node.id]
        return node


def rename(code):
    tree = ast.parse(code)
    imported = {a.asname or a.name.split(".")[0] for n in ast.walk(tree)
                if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    funcs, args, local = [], [], []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append(n.name)
        elif isinstance(n, ast.arg):
            args.append(n.arg)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            local.append(n.id)
    mapping, seen = {}, set()
    for prefix, names in (("f", funcs), ("a", args), ("v", local)):
        k = 0
        for name in names:
            if name in seen or name in imported or name == "self":
                continue
            seen.add(name)
            k += 1
            mapping[name] = f"{prefix}{k}"
    bound = set(mapping)
    new = Renamer(bound, mapping).visit(tree)
    # function names inside docstrings (examples such as >>> below_zero([1, 2]))
    for n in ast.walk(new):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) \
                and isinstance(n.body[0].value.value, str):
            doc = n.body[0].value.value
            for old, newname in mapping.items():
                if old in funcs:
                    doc = doc.replace(old + "(", newname + "(")
            n.body[0].value.value = doc
    return ast.unparse(new) + "\n", mapping


# ---------------------------------------------------------------- evidence
def out_of_fold_ranks(features_file):
    from experiment import cv_scores
    df = pd.read_csv(features_file)
    df = df.sort_values(["pid", "line"], kind="stable").reset_index(drop=True)
    df = df[df.groupby("pid")["line"].transform("size") >= 5].reset_index(drop=True)
    feats = [c for c in df.columns if any(f(c) for f in FEATURE_GROUPS.values())]
    free = [c for c in feats if not FEATURE_GROUPS["sbfl"](c)]
    df["score"] = cv_scores(df, free)
    return {pid: g.sort_values("score", ascending=False)["line"].head(5).tolist()
            for pid, g in df.groupby("pid")}


def load_pool():
    pool = defaultdict(list)  # task -> [(model, sample, outputs, line set)]
    for ev in sorted((D / "evaluated").glob("*.jsonl")):
        tr_file = D / "traces" / (ev.stem + ".pkl.gz")
        if not tr_file.exists():
            continue
        with gzip.open(tr_file) as f:
            traces = pickle.load(f)
        for line in open(ev):
            r = json.loads(line)
            tr = traces.get((r["task_id"], r["sample"]))
            if tr is None:
                continue
            code = normalize(r["code"]) or ""
            pool[r["task_id"]].append((r["model"], r["sample"], [t[1] for t in tr],
                                       {l.strip() for l in code.splitlines()}))
    return pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", default=str(D / "labeled" / "prompt_labels"),
                    help="folder with the bugs.jsonl, traces.pkl.gz and lines_leave_fix_out.csv.gz "
                         "that the prompts were built from")
    a = ap.parse_args()
    fz = Path(a.frozen)
    prompts = [json.loads(l) for l in open(RES / "llm_baseline_prompts.jsonl")]
    bugs = {f"{b['model']}|{b['task_id']}|{b['sample']}": b
            for b in map(json.loads, open(fz / "bugs.jsonl")) if b["category"] == "localized"}
    with gzip.open(fz / "traces.pkl.gz") as f:
        bug_traces = pickle.load(f)
    problems = load_problems()
    pool = load_pool()
    print("computing out of fold ranker predictions...", flush=True)
    ranked = out_of_fold_ranks(fz / "lines_leave_fix_out.csv.gz")

    n_ren_ok = n_detect = 0
    with open(RES / "llm_evidence.jsonl", "w") as fe, open(RES / "llm_renamed.jsonl", "w") as fr:
        for i, x in enumerate(prompts, 1):
            b = bugs[x["pid"]]
            p = problems[b["task_id"]]
            code = x["code"]
            tr = bug_traces[(b["task_id"], b["model"], b["sample"])]
            outs = [t[1] for t in tr]
            added = ({l.strip() for l in b["fixed_code"].splitlines()}
                     - {l.strip() for l in code.splitlines()})
            others = [o for o in pool[b["task_id"]]
                      if (o[0], o[1]) != (b["model"], b["sample"]) and len(o[2]) == len(outs)
                      and not (added and added <= o[3])]
            inputs = select_inputs(p)
            dis = []
            for k in range(len(outs)):
                if tr[k][3]:  # skipped (stuck loop)
                    continue
                c = Counter(o[2][k] for o in others)
                if not c:
                    continue
                maj, cnt = c.most_common(1)[0]
                if outs[k] != maj:
                    dis.append((len(repr(inputs[k])), k, maj, round(100 * cnt / sum(c.values()))))
            dis.sort()
            shown = dis[:3]
            n_detect += bool(dis)
            trace_input = inputs[shown[0][1]] if shown else inputs[0]
            tv = trace_values(p, code, trace_input, per_test_timeout=1, max_events=40)
            trace = [{"line": e["line"], "state": ", ".join(f"{k}={v}" for k, v in e["changed"].items())}
                     for e in tv["events"]]
            if tv.get("error"):
                trace.append({"line": trace[-1]["line"] if trace else 0, "state": f"raised {tv['error']}"})
            lines = code.splitlines()
            n_pool = max(len(others), 1)
            rare = []
            for ln in sorted(executable_lines(code)):
                text = lines[ln - 1].strip()
                pct = round(100 * sum(text in o[3] for o in others) / n_pool)
                if pct <= 10:
                    rare.append({"line": ln, "pct": pct, "text": text[:100]})
            rare = sorted(rare, key=lambda r: (r["pct"], r["line"]))[:5]
            evidence = {"n_pool": len(others),
                        "disagreements": [{"input": repr(inputs[k])[:200], "got": outs[k],
                                           "majority": maj, "agree": agree}
                                          for _, k, maj, agree in shown],
                        "trace": trace, "rare": rare, "ranked": ranked.get(x["pid"], [])}
            fe.write(json.dumps({"pid": x["pid"], "evidence": evidence}) + "\n")

            try:
                renamed, mapping = rename(code)
                ok = len(renamed.splitlines()) == len(lines)
            except Exception:  # noqa: BLE001
                ok = False
            if ok:
                n_ren_ok += 1
                fr.write(json.dumps({"pid": x["pid"], "renamed_code": renamed, "mapping": mapping}) + "\n")
            if i % 100 == 0:
                print(f"  {i}/{len(prompts)}", flush=True)
    print(f"evidence for {len(prompts)} programs; pseudo oracle found disagreements in {n_detect}")
    print(f"renamed {n_ren_ok} programs with identical line numbers")


if __name__ == "__main__":
    main()
