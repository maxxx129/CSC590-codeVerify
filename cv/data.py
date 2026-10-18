"""Load HumanEval+ problems and pick test inputs."""
import gzip
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "HumanEvalPlus.jsonl.gz"


def load_problems(path=RAW):
    """Return {task_id: problem dict}."""
    problems = {}
    with gzip.open(path, "rt") as f:
        for line in f:
            p = json.loads(line)
            problems[p["task_id"]] = p
    return problems


def select_inputs(problem, max_plus=200, seed=0):
    """All base inputs plus a fixed random sample of the extra (plus) inputs.

    The full plus set has up to ~1000 inputs per problem. Tracing every line for
    every input is slow, so we sample. The seed keeps the sample identical across
    runs so results are reproducible.
    """
    base = list(problem["base_input"])
    plus = list(problem["plus_input"])
    if len(plus) > max_plus:
        rng = random.Random(f"{problem['task_id']}:{seed}")
        plus = rng.sample(plus, max_plus)
    return base + plus


def full_program(problem, completion):
    """Build the program we actually run.

    Models are asked to return the whole function, so if the completion already
    defines the entry point we use it as is. Otherwise it is treated as a body
    continuation of the prompt (classic HumanEval style).
    """
    if f"def {problem['entry_point']}" in completion:
        return completion
    return problem["prompt"] + completion


def canonical_program(problem):
    return problem["prompt"] + problem["canonical_solution"]
