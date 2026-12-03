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
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.data import load_problems  # noqa: E402
from cv.models import Model, extract_code  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "generations"


def parses(code):
    try:
        compile(code, "<solution>", "exec")
        return True
    except (SyntaxError, ValueError):
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--samples", type=int, default=5)
    ap.add_argument("--limit", type=int, default=164)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--base-url")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--redo-invalid", action="store_true",
                    help="regenerate saved samples whose code does not parse (e.g. cut off)")
    a = ap.parse_args()

    model = Model(a.model, base_url=a.base_url, temperature=a.temperature, max_tokens=a.max_tokens)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (a.model.replace(":", "__").replace("/", "_") + ".jsonl")
    done = set()
    if path.exists():
        rows = [json.loads(line) for line in open(path)]
        if a.redo_invalid:
            keep = [r for r in rows if parses(extract_code(r.get("raw") or r["completion"]))]
            print(f"--redo-invalid: {len(rows) - len(keep)} saved samples do not parse and will be redone")
            with open(path, "w") as f:
                for r in keep:
                    r["completion"] = extract_code(r.get("raw") or r["completion"])
                    f.write(json.dumps(r) + "\n")
            rows = keep
        done = {(r["task_id"], r["sample"]) for r in rows}

    problems = list(load_problems().values())[: a.limit]
    jobs = [(p, s) for p in problems for s in range(a.samples) if (p["task_id"], s) not in done]
    print(f"{len(jobs)} calls to make ({len(done)} already done) -> {path}")

    fatal = threading.Event()

    def work(job):
        p, s = job
        if fatal.is_set():
            return None
        for attempt in range(4):
            try:
                code, raw, extra = model.complete(p["prompt"])
                return {"task_id": p["task_id"], "model": a.model, "sample": s,
                        "temperature": None if a.model.startswith("anthropic:") else a.temperature,
                        "max_tokens": a.max_tokens, "completion": code, "raw": raw, **extra}
            except Exception as e:  # noqa: BLE001
                status = getattr(e, "status_code", None)
                msg = str(getattr(e, "message", e))[:300]
                if status in (400, 401, 403, 404):
                    # bad key, no credit, unknown model: retrying cannot help
                    if not fatal.is_set():
                        fatal.set()
                        print(f"\nStopping: the API rejected the request ({status}).\n{msg}\n")
                    return None
                wait = 2 ** attempt * 5  # rate limit, overload or network: wait and retry
                print(f"  {p['task_id']}#{s} {type(e).__name__} ({status}), retry in {wait}s: {msg[:120]}")
                time.sleep(wait)
        return None

    with open(path, "a") as f, ThreadPoolExecutor(a.threads) as ex:
        for i, row in enumerate(ex.map(work, jobs), 1):
            if row:
                f.write(json.dumps(row) + "\n")
                f.flush()
            if i % 25 == 0 and not fatal.is_set():
                print(f"  {i}/{len(jobs)}")
    if fatal.is_set():
        sys.exit(1)


if __name__ == "__main__":
    main()
