"""Remove exact duplicate programs (same AST) per problem from a generation file.

API models often return the same program for several samples of a problem.
Duplicates would count the same bug several times, so like the imported
EvalPlus samples we keep one copy and record how often it appeared.

Usage: python scripts/dedupe_generations.py data/generations/<model>.jsonl
       (rewrites the file in place; the original is kept in data/generations/all_samples/)
"""
import ast
import json
import shutil
import sys
import warnings
from collections import Counter, OrderedDict
from pathlib import Path

warnings.filterwarnings("ignore")


def norm(code):
    try:
        return ast.dump(ast.parse(code))
    except SyntaxError:
        return "SYNTAX:" + code


def main(path):
    path = Path(path)
    original = path.parent / "all_samples" / path.name
    original.parent.mkdir(exist_ok=True)
    if not original.exists():
        shutil.copy(path, original)
    rows = [json.loads(l) for l in open(original)]
    groups = OrderedDict()
    for r in sorted(rows, key=lambda r: (int(r["task_id"].split("/")[1]), r["sample"])):
        groups.setdefault((r["task_id"], norm(r["completion"])), []).append(r)
    per_task, out = Counter(), []
    for (tid, _), rs in groups.items():
        r = dict(rs[0])
        r["frequency"], r["sample"] = len(rs), per_task[tid]
        per_task[tid] += 1
        out.append(r)
    with open(path, "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(f"{len(rows)} samples -> {len(out)} unique programs")


if __name__ == "__main__":
    main(sys.argv[1])
