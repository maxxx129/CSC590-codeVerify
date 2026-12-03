"""Run untrusted generated code in a separate, limited process.

This is a light sandbox: a fresh isolated interpreter, CPU and memory limits,
a wall clock timeout, and a throwaway working directory. For the real
experiments, run the whole pipeline inside the Docker container (see
Dockerfile) so generated code also has no network and no access to your files.
"""
import json
import os
import pickle
import resource
import subprocess
import sys
import tempfile
from pathlib import Path

from .data import canonical_program, select_inputs

WORKER = Path(__file__).resolve().parent / "_worker.py"
CACHE = Path(__file__).resolve().parent.parent / "data" / "expected"


def _limits(cpu_seconds, mem_mb):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        mem = mem_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        os.setsid()
    return apply


def _run_worker(job, wall_timeout, cpu_seconds=60, mem_mb=1024):
    with tempfile.TemporaryDirectory() as tmp:
        job_path, out_path = Path(tmp, "job.pkl"), Path(tmp, "out")
        pickle.dump(job, open(job_path, "wb"))
        try:
            subprocess.run(
                [sys.executable, "-I", str(WORKER), str(job_path), str(out_path)],
                cwd=tmp, timeout=wall_timeout, capture_output=True,
                preexec_fn=_limits(cpu_seconds, mem_mb),
            )
        except subprocess.TimeoutExpired:
            return None
        if not out_path.exists():
            return None
        if job.get("mode") == "expected":
            return pickle.load(open(out_path, "rb"))
        return json.load(open(out_path))


def expected_outputs(problem, inputs):
    """Run the canonical solution on the inputs once and cache the answers."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (problem["task_id"].replace("/", "_") + f"_{len(inputs)}.pkl")
    if key.exists():
        return pickle.load(open(key, "rb"))
    job = {"code": canonical_program(problem), "entry_point": problem["entry_point"],
           "inputs": inputs, "mode": "expected", "per_test_timeout": 10}
    res = _run_worker(job, wall_timeout=600)
    if res is None:
        raise RuntimeError(f"canonical solution failed for {problem['task_id']}")
    values = [r["value"] for r in res]
    pickle.dump(values, open(key, "wb"))
    return values


def run_tests(problem, code, max_plus=200, per_test_timeout=2, stop_on_fail=False):
    """Execute `code` on the problem's tests.

    Returns a dict with overall pass/fail and, for every test, whether it
    passed and which line numbers of `code` it executed. The per-test line
    sets are the raw material for fault localization.
    """
    inputs = select_inputs(problem, max_plus=max_plus)
    expected = expected_outputs(problem, inputs)
    job = {"code": code, "entry_point": problem["entry_point"], "inputs": inputs,
           "expected": expected, "atol": problem.get("atol", 0),
           "per_test_timeout": per_test_timeout, "mode": "test",
           "stop_on_fail": stop_on_fail}
    wall = 30 + per_test_timeout * len(inputs) // 4
    results = _run_worker(job, wall_timeout=wall)
    if results is None:
        return {"status": "crashed", "passed": False, "tests": []}
    passed = all(r["passed"] for r in results)
    return {"status": "pass" if passed else "fail", "passed": passed,
            "n_tests": len(results), "n_failed": sum(not r["passed"] for r in results),
            "tests": results}


def trace_values(problem, code, args, per_test_timeout=2, max_events=40):
    """Variable values after each executed line, for one input (one call)."""
    job = {"code": code, "entry_point": problem["entry_point"], "inputs": [args],
           "per_test_timeout": per_test_timeout, "mode": "values", "max_events": max_events}
    return _run_worker(job, wall_timeout=30) or {"events": [], "error": "crashed"}
