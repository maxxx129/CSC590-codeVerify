"""Ask an LLM which lines are buggy, under several conditions.

Steps, so the API calls can run on any machine (including Windows) while the
steps that execute code run where the sandbox works:

  prepare   (Linux or WSL) pick the benchmark programs and record their failing
            tests -> data/results/llm_baseline_prompts.jsonl
  run       (any machine, needs an API key) send prompts, save answers to
            data/results/llm_baseline_<model>[_<variant>].jsonl; resumes
  score     (any machine) Top 1/3/5 and EXAM from saved answers

Variants (--variant):
  tests      code plus three failing tests with expected outputs (default)
  code_only  code alone
  evidence   code plus CodeVerify's oracle free evidence, read from
             data/results/llm_evidence.jsonl (scripts/build_evidence.py)
  renamed    code only, with functions and variables renamed so the code no
             longer looks like the well known HumanEval solutions, read from
             data/results/llm_renamed.jsonl (scripts/build_evidence.py)

Lines the model does not list are treated as ranked after every listed line.

Usage:
  python scripts/llm_baseline.py run --model anthropic:claude-haiku-5-5 --variant evidence
  python scripts/llm_baseline.py score --model anthropic:claude-haiku-5-5 --variant evidence
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys, "set_int_max_str_digits"):  # some expected outputs are huge integers
    sys.set_int_max_str_digits(0)

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "data" / "results"
PROMPTS = RES / "llm_baseline_prompts.jsonl"
EXTRA = {"evidence": RES / "llm_evidence.jsonl", "renamed": RES / "llm_renamed.jsonl"}


def out_path(model, variant):
    tag = model.replace(":", "__").replace("/", "_")
    return RES / f"llm_baseline_{tag}{'' if variant == 'tests' else '_' + variant}.jsonl"


def prepare(n, min_lines):
    from cv.data import load_problems, select_inputs
    from cv.fl import executable_lines
    from cv.sandbox import expected_outputs, run_tests

    bugs = [json.loads(l) for l in open(ROOT / "data" / "labeled" / "bugs.jsonl")]
    bugs = [b for b in bugs if b["category"] == "localized"
            and len(executable_lines(b["code"])) >= min_lines]
    random.Random(0).shuffle(bugs)
    problems = load_problems()
    with open(PROMPTS, "w") as f:
        for b in bugs[:n]:
            p = problems[b["task_id"]]
            inputs = select_inputs(p)
            expected = expected_outputs(p, inputs)
            res = run_tests(p, b["code"], per_test_timeout=1)
            fails = [{"input": repr(i)[:200], "expected": repr(e)[:200],
                      "got": t.get("got") or t["error"]}
                     for i, e, t in zip(inputs, expected, res["tests"])
                     if not t["passed"] and not t.get("skipped")][:3]
            f.write(json.dumps({"pid": f"{b['model']}|{b['task_id']}|{b['sample']}",
                                "code": b["code"], "failures": fails,
                                "bug_lines": b["bug_lines"],
                                "candidates": sorted(executable_lines(b["code"]))}) + "\n")
    print(f"wrote {min(n, len(bugs))} prompts to {PROMPTS}")


def load_items(variant):
    items = [json.loads(l) for l in open(PROMPTS)]
    if variant in EXTRA:
        extra = {json.loads(l)["pid"]: json.loads(l) for l in open(EXTRA[variant])}
        items = [dict(x, **extra[x["pid"]]) for x in items if x["pid"] in extra]
    return items


def run(model, base_url, variant, redo_empty=False):
    from cv.llm_localize import LLMLocalizer
    items = load_items(variant)
    loc = LLMLocalizer(model, base_url=base_url)
    path = out_path(model, variant)
    done = set()
    if path.exists():
        saved = [json.loads(l) for l in open(path)]
        if redo_empty:  # answers with no line numbers, e.g. a response that was cut off
            keep = [r for r in saved if r["predicted"]]
            print(f"--redo-empty: {len(saved) - len(keep)} empty answers will be redone")
            with open(path, "w") as f:
                for r in keep:
                    f.write(json.dumps(r) + "\n")
            saved = keep
        done = {r["pid"] for r in saved}
    todo = [x for x in items if x["pid"] not in done]
    print(f"{len(todo)} prompts to send ({len(done)} already done), variant {variant}")
    with open(path, "a") as f:
        for i, x in enumerate(todo, 1):
            try:
                if variant == "tests":
                    lines, raw = loc.localize(x["code"], failures=x["failures"])
                elif variant == "evidence":
                    lines, raw = loc.localize(x["code"], evidence=x["evidence"])
                elif variant == "renamed":
                    lines, raw = loc.localize(x["renamed_code"])
                else:
                    lines, raw = loc.localize(x["code"])
            except Exception as e:  # noqa: BLE001
                status = getattr(e, "status_code", None)
                if status in (400, 401, 403, 404):  # bad key, no credit, unknown model
                    print(f"\nStopping: the API rejected the request ({status}).\n{e}")
                    sys.exit(1)
                print(f"  {x['pid']}: {type(e).__name__}: {str(e)[:150]}")
                continue
            f.write(json.dumps({"pid": x["pid"], "predicted": lines, "raw": raw}) + "\n")
            f.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}")
    print(f"answers saved to {path}")


def score(model, variant):
    items = {json.loads(l)["pid"]: json.loads(l) for l in open(PROMPTS)}
    answers = [json.loads(l) for l in open(out_path(model, variant))]
    rows = []
    for a in answers:
        x = items[a["pid"]]
        listed = [l for l in dict.fromkeys(a["predicted"]) if l in x["candidates"]]
        ranks = [listed.index(l) + 1 for l in x["bug_lines"] if l in listed]
        rows.append({"rank": min(ranks) if ranks else len(x["candidates"]),
                     "n": len(x["candidates"]), "single": len(x["bug_lines"]) == 1})
    for name, sub in [("all", rows), ("single line bugs", [r for r in rows if r["single"]])]:
        n = len(sub)
        if not n:
            continue
        tops = " ".join(f"Top{k} {100 * sum(r['rank'] <= k for r in sub) / n:.1f}%" for k in (1, 3, 5))
        exam = 100 * sum(r["rank"] / r["n"] for r in sub) / n
        print(f"{name:<18} n={n:<4} {tops}  EXAM {exam:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["prepare", "run", "score"])
    ap.add_argument("--model")
    ap.add_argument("--base-url")
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--min-lines", type=int, default=5)
    ap.add_argument("--redo-empty", action="store_true")
    ap.add_argument("--variant", default="tests", choices=["tests", "code_only", "evidence", "renamed"])
    a = ap.parse_args()
    if a.step == "prepare":
        prepare(a.n, a.min_lines)
    elif a.step == "run":
        run(a.model, a.base_url, a.variant, a.redo_empty)
    else:
        score(a.model, a.variant)


if __name__ == "__main__":
    main()
