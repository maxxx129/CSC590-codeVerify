"""Per line feature extraction for the learned ranker.

Signals (each line of each buggy program becomes one row):

  sbfl_*     spectrum based scores using the true test oracle
  pseudo_*   the same scores using the oracle free pseudo oracle: the
             majority output of the other LLM programs for the same problem
             on each input (no reference solution and no expected outputs)
  stat_*     Pylint, mypy and Bandit warning counts on the line
  syn_*      what kind of statement the line is and what it contains
  cons_*     cross sample consensus: how many other generated programs for the
             same problem contain exactly this line (no correctness labels used)

The pseudo oracle and consensus signals are the AI specific signals designed
in this project: they exist only because we can sample several solutions.
"""
import ast
from collections import Counter

from .fl import FORMULAS, executable_lines

STMT_KINDS = ["Return", "If", "For", "While", "Assign", "AugAssign", "Expr", "Try", "With"]
HEADER_FIELDS = {"If": ["test"], "While": ["test"], "For": ["target", "iter"],
                 "With": ["items"], "Try": []}


def pseudo_oracle(pool_outputs):
    """pool_outputs: list of output lists (one per other program, same inputs).
    Returns (majority output per input, agreement share per input)."""
    n_inputs = len(pool_outputs[0]) if pool_outputs else 0
    maj, share = [], []
    for i in range(n_inputs):
        c = Counter(o[i] for o in pool_outputs if i < len(o))
        out, k = c.most_common(1)[0]
        maj.append(out)
        share.append(k / sum(c.values()))
    return maj, share


def _spectrum(tests, cands, failing_flags):
    fail_sets = [set(t[2]) for t, f in zip(tests, failing_flags) if f]
    pass_sets = [set(t[2]) for t, f in zip(tests, failing_flags) if not f]
    F, P = len(fail_sets), len(pass_sets)
    out = {}
    for ln in cands:
        ef = sum(ln in s for s in fail_sets)
        ep = sum(ln in s for s in pass_sets)
        counts = (ef, ep, F - ef, P - ep)
        out[ln] = {name: fn(*counts) for name, fn in FORMULAS.items()}
        out[ln]["ef_ratio"] = ef / F if F else 0.0
        out[ln]["ep_ratio"] = ep / P if P else 0.0
    return out, F


def _rank_norm(scores):
    """Position of each line when sorted by score, scaled to 0..1 (0 = top)."""
    order = sorted(scores, key=lambda ln: -scores[ln])
    n = max(len(order) - 1, 1)
    return {ln: i / n for i, ln in enumerate(order)}


def _syntax(code):
    tree = ast.parse(code)
    info = {}

    def visit(node, depth):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt) and not isinstance(
                    child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                kind = type(child).__name__
                if kind in HEADER_FIELDS:
                    parts = [getattr(child, f) for f in HEADER_FIELDS[kind]]
                    sub = [n for p in parts for x in (p if isinstance(p, list) else [p])
                           for n in ast.walk(x)]
                else:
                    sub = list(ast.walk(child))
                d = info.setdefault(child.lineno, Counter())
                d["kind_" + (kind if kind in STMT_KINDS else "Other")] = 1
                d["depth"] = max(d["depth"], depth)
                for n in sub:
                    if isinstance(n, ast.Compare):
                        d["compare"] += 1
                    elif isinstance(n, ast.BinOp):
                        d["binop"] += 1
                    elif isinstance(n, ast.BoolOp):
                        d["boolop"] += 1
                    elif isinstance(n, (ast.Subscript, ast.Slice)):
                        d["index"] += 1
                    elif isinstance(n, ast.Call):
                        d["call"] += 1
                    elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) \
                            and not isinstance(n.value, bool):
                        d["number"] += 1
                    elif isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                        d["comprehension"] += 1
                    elif isinstance(n, ast.Lambda):
                        d["lambda"] += 1
            visit(child, depth + (1 if isinstance(child, ast.stmt) else 0))

    visit(tree, 0)
    return info


def program_rows(rec, tests, pool_outputs, pool_codes, static):
    """Feature rows for one buggy program.

    rec           labeled record (code, bug_lines, task_id, ...)
    tests         its trace: list of (passed, output, lines, skipped)
    pool_outputs  output lists of the other programs for this problem
    pool_codes    normalized code of the other programs for this problem
    static        {line: {"pylint", "mypy", "bandit"}} for this program
    """
    code = rec["code"]
    lines = code.splitlines()
    cands = sorted(executable_lines(code))
    tests = [t for t in tests if not t[3]]  # drop skipped (stuck loop) tests
    if not cands or not tests:
        return []

    true_fail = [not t[0] for t in tests]
    sbfl, F = _spectrum(tests, cands, true_fail)

    maj, share = pseudo_oracle(pool_outputs) if pool_outputs else ([], [])
    pseudo_fail = [maj[i] != t[1] if i < len(maj) else False for i, t in enumerate(tests)]
    pseudo, PF = _spectrum(tests, cands, pseudo_fail)

    syn = _syntax(code)
    pool_line_sets = [set(l.strip() for l in c.splitlines()) for c in pool_codes]
    n_pool = max(len(pool_line_sets), 1)

    # labels: map any non executable bug line to the nearest executable one
    labels = set(rec.get("bug_lines", []))
    if labels and not labels & set(cands):
        mapped = set()
        for b in labels:
            after = [c for c in cands if c >= b]
            mapped.add(after[0] if after else cands[-1])
        labels = mapped

    o_rank = _rank_norm({ln: sbfl[ln]["ochiai"] for ln in cands})
    p_rank = _rank_norm({ln: pseudo[ln]["ochiai"] for ln in cands})
    n_exec = len(cands)
    rows = []
    for idx, ln in enumerate(cands):
        text = lines[ln - 1].strip()
        st = static.get(ln, {}) if static else {}
        sx = syn.get(ln, Counter())
        row = {
            "pid": f"{rec['model']}|{rec['task_id']}|{rec['sample']}",
            "task_id": rec["task_id"], "model": rec["model"], "line": ln,
            "label": int(ln in labels),
            # program level context
            "prog_n_exec": n_exec, "prog_fail_frac": F / len(tests),
            "prog_pseudo_fail_frac": PF / len(tests),
            "line_pos": idx / max(n_exec - 1, 1), "is_last": int(idx == n_exec - 1),
            # true oracle spectrum
            **{f"sbfl_{k}": v for k, v in sbfl[ln].items()}, "sbfl_rank": o_rank[ln],
            # oracle free spectrum
            **{f"pseudo_{k}": v for k, v in pseudo[ln].items()}, "pseudo_rank": p_rank[ln],
            # static analysis
            "stat_pylint": st.get("pylint", 0), "stat_mypy": st.get("mypy", 0),
            "stat_bandit": st.get("bandit", 0),
            # syntax
            "syn_depth": sx.get("depth", 0), "syn_len": len(text),
            **{f"syn_{k}": sx.get(k, 0) for k in
               ["compare", "binop", "boolop", "index", "call", "number", "comprehension", "lambda"]},
            **{f"syn_kind_{k}": sx.get("kind_" + k, 0) for k in STMT_KINDS + ["Other"]},
            # cross sample consensus
            "cons_line_frac": sum(text in s for s in pool_line_sets) / n_pool,
        }
        rows.append(row)
    return rows


FEATURE_GROUPS = {
    "sbfl": lambda c: c.startswith("sbfl_"),
    "pseudo": lambda c: c.startswith("pseudo_") or c == "prog_pseudo_fail_frac",
    "static": lambda c: c.startswith("stat_"),
    "syntax": lambda c: c.startswith("syn_") or c in ("line_pos", "is_last", "prog_n_exec"),
    "consensus": lambda c: c.startswith("cons_"),
}
