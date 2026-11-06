"""Automatic bug line labeling for failing LLM programs.

Idea: for a failing program, look at passing programs for the same problem
(from any model, plus the reference solution). Take the most similar ones,
compute their line diff against the buggy program, and search for the
smallest subset of diff hunks that makes the buggy program pass every test.
The buggy lines touched by that minimal, test verified fix are the labels.

Both programs are normalized with ast.unparse first, so comments, blank
lines and formatting differences do not show up as edits. All later stages
(fault localization, features, ranking) work on the normalized buggy code,
so line numbers stay consistent.

Programs whose minimal fix touches more than MAX_BUG_LINES lines are
labeled "rewrite": the model got the approach wrong rather than making a
local mistake, and line level localization is not meaningful for them.
They are counted and reported but left out of the localization benchmark.
"""
import ast
import difflib
import itertools
import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)

MAX_BUG_LINES = 5
MAX_HUNKS = 4          # subsets of up to this many hunks are searched
MAX_CANDIDATES = 6     # nearest passing programs tried per buggy program


def normalize(code):
    """Canonical formatting; None if the code does not parse."""
    try:
        return ast.unparse(ast.parse(code)) + "\n"
    except (SyntaxError, ValueError, RecursionError):
        return None


def hunks(buggy_lines, fixed_lines):
    """Non equal opcodes of the line diff, as (tag, i1, i2, j1, j2)."""
    sm = difflib.SequenceMatcher(a=buggy_lines, b=fixed_lines, autojunk=False)
    return [op for op in sm.get_opcodes() if op[0] != "equal"]


def apply(buggy_lines, fixed_lines, chosen):
    """Apply a subset of hunks (sorted by position) to the buggy lines."""
    out, pos = [], 0
    for tag, i1, i2, j1, j2 in sorted(chosen, key=lambda h: h[1]):
        out.extend(buggy_lines[pos:i1])
        out.extend(fixed_lines[j1:j2])
        pos = i2
    out.extend(buggy_lines[pos:])
    return out


def bug_lines_of(chosen, n_lines):
    """1 based buggy line numbers touched by the chosen hunks.

    Replaced or deleted lines are labeled directly. For a pure insertion
    (missing code) we label the line just before the insertion point, or the
    first line if inserting at the top: the usual convention for omission
    faults, which have no buggy line of their own.
    """
    lines = set()
    for tag, i1, i2, j1, j2 in chosen:
        if tag in ("replace", "delete"):
            lines.update(range(i1 + 1, i2 + 1))
        else:  # insert
            lines.add(max(i1, 1) if i1 <= n_lines else n_lines)
    return sorted(lines)


def diff_size(a, b):
    return sum(max(i2 - i1, j2 - j1) for _, i1, i2, j1, j2 in hunks(a, b))


def find_minimal_fix(buggy_norm, passing_norms, passes, max_runs=30):
    """Search for the smallest test verified fix.

    buggy_norm     normalized buggy code
    passing_norms  normalized code of passing programs for the same problem
    passes(code)   runs the tests, True if all pass

    Returns dict(fixed_code, bug_lines, n_hunks, edit_kind, source_rank) or None.
    """
    b = buggy_norm.splitlines()
    runs = 0
    cands = sorted({p for p in passing_norms if p and p != buggy_norm},
                   key=lambda p: diff_size(b, p.splitlines()))[:MAX_CANDIDATES]
    best = None
    for rank, cand in enumerate(cands):
        f = cand.splitlines()
        hs = hunks(b, f)
        if not hs or len(hs) > 2 * MAX_HUNKS:
            continue
        if best and diff_size(b, f) > 3 * len(best["bug_lines"]) + 6:
            break  # remaining candidates are much further away
        for k in range(1, min(len(hs), MAX_HUNKS) + 1):
            found = None
            for subset in itertools.combinations(hs, k):
                labels = bug_lines_of(subset, len(b))
                if best and len(labels) >= len(best["bug_lines"]):
                    continue
                code = "\n".join(apply(b, f, subset)) + "\n"
                runs += 1
                if runs > max_runs:
                    return best
                if passes(code):
                    kinds = {t for t, *_ in subset}
                    found = {"fixed_code": code, "bug_lines": labels, "n_hunks": k,
                             "edit_kind": "+".join(sorted(kinds)), "source_rank": rank}
                    break
            if found:
                best = found
                break
        if best and len(best["bug_lines"]) == 1:
            break  # cannot do better than one line
    return best
