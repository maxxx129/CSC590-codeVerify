"""Inject single, known bugs into correct code (mutation testing).

Each mutant changes exactly one AST node, so we know the true bug line for
free. These controlled bugs let us test the localization pipeline before we
have real LLM bugs, and they are a useful comparison point in the report:
are LLM bugs harder to localize than classic mutants?
"""
import ast
import random

CMP_SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
            ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv,
            ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}
BOOL_SWAP = {ast.And: ast.Or, ast.Or: ast.And}


def _sites(tree):
    """Every place a single mutation can be applied: (kind, node, detail)."""
    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                if type(op) in CMP_SWAP:
                    sites.append(("compare", node, i))
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
            sites.append(("binop", node, None))
        elif isinstance(node, ast.BoolOp) and type(node.op) in BOOL_SWAP:
            sites.append(("boolop", node, None))
        elif (isinstance(node, ast.Constant) and type(node.value) is int
              and not isinstance(node.value, bool)):
            sites.append(("off_by_one", node, None))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            sites.append(("drop_not", node, None))
    return sites


def _apply(tree, site_index):
    sites = _sites(tree)
    kind, node, detail = sites[site_index]
    if kind == "compare":
        node.ops[detail] = CMP_SWAP[type(node.ops[detail])]()
    elif kind == "binop":
        node.op = BIN_SWAP[type(node.op)]()
    elif kind == "boolop":
        node.op = BOOL_SWAP[type(node.op)]()
    elif kind == "off_by_one":
        node.value = node.value + 1
    elif kind == "drop_not":
        # replace `not x` by `x`: rewrite parent reference via a marker
        node.op = ast.UAdd()  # +bool(x) behaves like x for truthiness checks
    return kind, node.lineno


def mutants(code, entry_point, n=5, seed=0):
    """Yield up to n single mutation variants of the function body.

    Only mutates inside the entry point function (not the prompt's imports or
    docstring). Returns dicts with the mutated code, true bug line and kind.
    """
    tree = ast.parse(code)
    fn = next(n_ for n_ in ast.walk(tree)
              if isinstance(n_, ast.FunctionDef) and n_.name == entry_point)
    body_start = fn.body[0].end_lineno if (
        fn.body and isinstance(fn.body[0], ast.Expr)) else fn.lineno
    candidates = [i for i, (_, node, _) in enumerate(_sites(tree))
                  if fn.lineno < node.lineno <= fn.end_lineno and node.lineno > body_start]
    rng = random.Random(f"{entry_point}:{seed}")
    rng.shuffle(candidates)
    out, seen = [], set()
    for idx in candidates:
        t = ast.parse(code)
        kind, line = _apply(t, idx)
        new = ast.unparse(t)
        if new in seen:
            continue
        seen.add(new)
        # ast.unparse reformats the code, so find the changed line by diffing
        # against the unparsed original rather than trusting the old line number
        out.append({"code": new, "kind": kind, "orig_line": line,
                    "bug_lines": _diff_lines(ast.unparse(ast.parse(code)), new)})
        if len(out) >= n:
            break
    return out


def _diff_lines(a, b):
    a_l, b_l = a.splitlines(), b.splitlines()
    return [i + 1 for i, (x, y) in enumerate(zip(b_l, a_l)) if x != y]
