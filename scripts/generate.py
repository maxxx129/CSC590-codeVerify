"""Step 1 of the real dataset: have each model solve each problem several times.

Writes one JSON line per sample to data/generations/<model>.jsonl and resumes
where it left off if interrupted, so you never pay for the same call twice.

Examples:
  python scripts/generate.py --model anthropic:claude-haiku-5-5 --samples 5
  python scripts/generate.py --model openai:<model-name> --samples 5 --limit 20
  python scripts/generate.py --model local:qwen2.5-coder-7b-instruct \
      --base-url http://localhost:8000/v1 --samples 5
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import load_problems  # noqa: E402
from cv.models import Model  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "generations"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--samples", type=int, default=5)
    ap.add_argument("--limit", type=int, default=164)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--base-url")
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()

    model = Model(a.model, base_url=a.base_url, temperature=a.temperature)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (a.model.replace(":", "__").replace("/", "_") + ".jsonl")
    done = set()
    if path.exists():
        for line in open(path):
            r = json.loads(line)
            done.add((r["task_id"], r["sample"]))

    problems = list(load_problems().values())[: a.limit]
    jobs = [(p, s) for p in problems for s in range(a.samples) if (p["task_id"], s) not in done]
    print(f"{len(jobs)} calls to make ({len(done)} already done) -> {path}")

    def work(job):
        p, s = job
        for attempt in range(4):
            try:
                code, raw, extra = model.complete(p["prompt"])
                return {"task_id": p["task_id"], "model": a.model, "sample": s,
                        "temperature": a.temperature, "completion": code, "raw": raw, **extra}
            except Exception as e:  # noqa: BLE001  rate limits, timeouts
                wait = 2 ** attempt * 5
                print(f"  {p['task_id']}#{s} error {type(e).__name__}, retry in {wait}s")
                time.sleep(wait)
        return None

    with open(path, "a") as f, ThreadPoolExecutor(a.threads) as ex:
        for i, row in enumerate(ex.map(work, jobs), 1):
            if row:
                f.write(json.dumps(row) + "\n")
                f.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(jobs)}")


if __name__ == "__main__":
    main()
