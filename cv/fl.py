"""Spectrum based fault localization (SBFL).

Idea: a line executed by many failing tests and few passing tests is
suspicious. Each formula below turns four counts per line into a score:

  ef  failing tests that executed the line
  ep  passing tests that executed the line
  nf  failing tests that did not execute it
  np  passing tests that did not execute it

Ochiai is the usual default and works well in published comparisons.
"""
import ast
import math


def ochiai(ef, ep, nf, np_):
    d = math.sqrt((ef + nf) * (ef + ep))
    return ef / d if d else 0.0


def tarantula(ef, ep, nf, np_):
    tf, tp = ef + nf, ep + np_
    f = ef / tf if tf else 0.0
    p = ep / tp if tp else 0.0
    return f / (f + p) if (f + p) else 0.0


def dstar(ef, ep, nf, np_, star=2):
    d = ep + nf
    return (ef ** star) / d if d else float(ef ** star) * 1e6


FORMULAS = {"ochiai": ochiai, "tarantula": tarantula, "dstar": dstar}


def executable_lines(code):
    """Line numbers that hold statements (skip blanks, comments, docstrings)."""
    lines = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.stmt):
            if isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant):
                continue  # docstring or bare constant
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue  # the def line itself is not interesting
            lines.add(node.lineno)
    return lines


def spectrum(test_results, candidate_lines):
    test_results = [t for t in test_results if not t.get("skipped")]
    failing = [set(t["lines"]) for t in test_results if not t["passed"]]
    passing = [set(t["lines"]) for t in test_results if t["passed"]]
    counts = {}
    for ln in candidate_lines:
        ef = sum(ln in s for s in failing)
        ep = sum(ln in s for s in passing)
        counts[ln] = (ef, ep, len(failing) - ef, len(passing) - ep)
    return counts


def rank_lines(code, test_results, formula="ochiai"):
    """Return [(line_no, score, counts)] sorted most suspicious first."""
    fn = FORMULAS[formula]
    counts = spectrum(test_results, executable_lines(code))
    scored = [(ln, fn(*c), c) for ln, c in counts.items()]
    # ties broken by line order so results are deterministic
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored


def rank_of(ranking, true_lines):
    """1 based rank of the best placed true bug line, using the worst case
    position among tied scores (the honest convention in FL papers)."""
    true_lines = set(true_lines)
    best = None
    for ln, score, _ in ranking:
        if ln in true_lines:
            worst_tie = sum(1 for _, s, _ in ranking if s >= score)
            best = worst_tie if best is None else min(best, worst_tie)
    return best
