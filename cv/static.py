"""Static analysis signal: Pylint, mypy and Bandit warnings mapped to lines.

Tools run once over a whole batch of programs (one file each) because
starting them per program is slow. Style messages are ignored; only errors
and warnings that can indicate a real bug are kept.

analyze(codes) -> list (same order as codes) of {line: {tool: count}} plus
the set of message codes per line, e.g. {12: {"pylint": 1, "mypy": 0,
"bandit": 0, "codes": ["W0631"]}}
"""
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

PYLINT_ARGS = ["--disable=all", "--enable=E,W", "--disable=W0611,W0613,W0612,W0105,W0107,W0301",
               "--output-format=json", "--score=n", "--jobs=2"]
# disabled: unused import / argument / variable, pointless string or pass,
# unnecessary semicolon; these are style noise in generated code
MYPY_RE = re.compile(r"^(p\d+)\.py:(\d+): error: (.*?)(?:  \[([\w-]+)\])?$")


def _empty():
    return defaultdict(lambda: {"pylint": 0, "mypy": 0, "bandit": 0, "codes": []})


def analyze(codes):
    results = [_empty() for _ in codes]
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, c in enumerate(codes):
            f = Path(tmp, f"p{i}.py")
            f.write_text(c)
            files.append(str(f))

        # Pylint, in chunks so the argument list stays reasonable
        for k in range(0, len(files), 400):
            r = subprocess.run([sys.executable, "-m", "pylint", *PYLINT_ARGS, *files[k:k + 400]],
                               capture_output=True, text=True, cwd=tmp)
            try:
                msgs = json.loads(r.stdout or "[]")
            except json.JSONDecodeError:
                msgs = []
            for m in msgs:
                i = int(Path(m["path"]).stem[1:])
                d = results[i][m["line"]]
                d["pylint"] += 1
                d["codes"].append(m["message-id"])

        # mypy: types are mostly absent in generated code, so this mainly
        # catches wrong attribute or call usage on annotated parameters
        r = subprocess.run([sys.executable, "-m", "mypy", "--ignore-missing-imports",
                            "--check-untyped-defs", "--no-error-summary", "--no-incremental",
                            "--follow-imports=skip", "--cache-dir=/dev/null", *files],
                           capture_output=True, text=True, cwd=tmp)
        for line in r.stdout.splitlines():
            m = MYPY_RE.match(line.strip())
            if m:
                i, ln = int(m.group(1)[1:]), int(m.group(2))
                d = results[i][ln]
                d["mypy"] += 1
                d["codes"].append("mypy:" + (m.group(4) or "misc"))

        # Bandit: security issues, rarely the functional bug but cheap to include
        r = subprocess.run([sys.executable, "-m", "bandit", "-q", "-f", "json", "-r", tmp],
                           capture_output=True, text=True)
        try:
            for issue in json.loads(r.stdout or "{}").get("results", []):
                i = int(Path(issue["filename"]).stem[1:])
                d = results[i][issue["line_number"]]
                d["bandit"] += 1
                d["codes"].append("bandit:" + issue["test_id"])
        except json.JSONDecodeError:
            pass
    return [dict(r) for r in results]
