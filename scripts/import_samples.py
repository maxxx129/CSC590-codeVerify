"""Import published LLM generated HumanEval solutions from the EvalPlus release.

The EvalPlus authors released the raw programs their paper evaluated
(github.com/evalplus/evalplus, release v0.1.0): one zip per model, with up to
200 samples per problem. This gives real bugs written by real LLMs without
spending any API credits. These models are from 2023, so the dataset is later
extended with current models through scripts/generate.py.

For each model and problem we drop exact duplicates (same AST) and keep the
most frequent unique programs, up to --per-task. Output goes to
data/generations/<model>.jsonl in the same format generate.py writes, so
evaluate.py handles both.

Download, e.g.:
  curl -L -o data/samples_raw/starcoder_temp_0.2.zip \
    https://github.com/evalplus/evalplus/releases/download/v0.1.0/starcoder_temp_0.2.zip

Usage: python scripts/import_samples.py [--per-task 8]
"""
import argparse
import ast
import json
import re
import sys
import warnings
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "samples_raw", ROOT / "data" / "generations"
PATTERN = re.compile(r"HumanEval_(\d+)/(\d+)\.py$")
warnings.filterwarnings("ignore", category=SyntaxWarning)  # old code with "\s" in strings


def normalize(code):
    try:
        return ast.dump(ast.parse(code))
    except SyntaxError:
        return "SYNTAX:" + code.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-task", type=int, default=8)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for zpath in sorted(RAW.glob("*.zip")):
        model = zpath.stem  # e.g. starcoder_temp_0.2
        temp = float(model.rsplit("_temp_", 1)[1])
        by_task = defaultdict(list)
        with zipfile.ZipFile(zpath) as zf:
            for name in zf.namelist():
                m = PATTERN.search(name)
                if not m or "__MACOSX" in name:
                    continue
                code = zf.read(name).decode("utf8", errors="replace")
                by_task[f"HumanEval/{m.group(1)}"].append(code)
        rows = []
        for task, codes in sorted(by_task.items(), key=lambda kv: int(kv[0].split("/")[1])):
            counts = Counter(normalize(c) for c in codes)
            first = {}
            for c in codes:
                first.setdefault(normalize(c), c)
            for i, (key, n) in enumerate(counts.most_common(a.per_task)):
                rows.append({"task_id": task, "model": f"evalplus:{model}", "sample": i,
                             "temperature": temp, "completion": first[key],
                             "frequency": n, "n_raw_samples": len(codes)})
        out = OUT / f"evalplus__{model}.jsonl"
        with open(out, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(f"{model}: {len(by_task)} tasks, {len(rows)} unique programs kept -> {out.name}")


if __name__ == "__main__":
    main()
