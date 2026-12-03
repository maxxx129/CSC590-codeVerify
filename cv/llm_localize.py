"""LLM localization (baselines and CodeVerify assisted) and explanations.

Three ways of asking a model which lines are buggy:

  tests      numbered code plus a few failing tests with expected outputs
  code_only  numbered code alone (the model must judge it against the docstring)
  evidence   numbered code plus CodeVerify's oracle free execution evidence:
             inputs where the program disagrees with the majority of other
             generated solutions, what the program computed line by line on one
             of those inputs, lines no other solution shares, and the ranker's
             most suspicious lines. No expected outputs are given.

Each asks for up to five line numbers, most likely first.
"""
import json
import re

from .models import Model

LOCALIZE_PROMPT = """The following Python function fails some tests.

```python
{numbered}
```

Failing tests:
{failures}

Which lines most likely contain the bug? Reply with only a JSON list of up to
5 line numbers, most likely first, for example [7, 3, 9]."""

CODE_ONLY_PROMPT = """The following Python function has a bug: it does not do what its
docstring describes for some inputs.

```python
{numbered}
```

Which lines most likely contain the bug? Reply with only a JSON list of up to
5 line numbers, most likely first, for example [7, 3, 9]."""

EVIDENCE_PROMPT = """The following Python function has a bug: it does not do what its
docstring describes for some inputs.

```python
{numbered}
```

An automated analysis ran this function and {n_pool} other independently written
solutions to the same problem on the same inputs. No expected outputs were
available, so the majority answer of the other solutions is shown instead. The
majority can be wrong, so treat this as evidence, not ground truth.

Inputs where this function disagrees with the majority:
{disagreements}

Line by line execution on the first input above (line: variable values after
the line ran):
{trace}

Lines that appear in few or none of the other solutions:
{rare}

Lines ranked most suspicious by a statistical model of execution and code
features, most suspicious first: {ranked}

Using the code and this evidence, which lines most likely contain the bug? Reply
with only a JSON list of up to 5 line numbers, most likely first, for example
[7, 3, 9]."""

EXPLAIN_PROMPT = """The following Python function fails some tests.

```python
{numbered}
```

Failing tests:
{failures}

An automated tool flagged line {line}: `{text}`
In at most two sentences, explain what is likely wrong with this line and how
it causes the failures above. If the line looks correct, say so."""


def numbered(code):
    return "\n".join(f"{i:>3}| {l}" for i, l in enumerate(code.splitlines(), 1))


def format_failures(failures, limit=3):
    out = []
    for f in failures[:limit]:
        exp = f" expected {f['expected']}," if f.get("expected") is not None else ""
        out.append(f"* input {f['input']}:{exp} got {f['got']}")
    return "\n".join(out)


def format_evidence(ev):
    dis = "\n".join(f"* input {d['input']}: this function returns {d['got']}, majority "
                    f"returns {d['majority']} ({d['agree']}% of other solutions agree)"
                    for d in ev["disagreements"]) or "(none found)"
    trace = "\n".join(f"  line {t['line']}: {t['state']}" for t in ev["trace"]) or "  (not available)"
    rare = "\n".join(f"* line {r['line']} (in {r['pct']}% of other solutions): {r['text']}"
                     for r in ev["rare"]) or "(none)"
    ranked = ", ".join(str(l) for l in ev["ranked"]) or "(not available)"
    return dict(n_pool=ev["n_pool"], disagreements=dis, trace=trace, rare=rare, ranked=ranked)


def parse_lines(text):
    m = re.search(r"\[[\d,\s]*\]", text)
    if not m:
        return [int(x) for x in re.findall(r"\b\d+\b", text)][:5]
    return [int(x) for x in json.loads(m.group(0))][:5]


def build_prompt(code, failures=None, evidence=None):
    if evidence is not None:
        return EVIDENCE_PROMPT.format(numbered=numbered(code), **format_evidence(evidence))
    if failures:
        return LOCALIZE_PROMPT.format(numbered=numbered(code), failures=format_failures(failures))
    return CODE_ONLY_PROMPT.format(numbered=numbered(code))


class LLMLocalizer:
    def __init__(self, spec, base_url=None):
        self.model = Model(spec, base_url=base_url, temperature=0.0, max_tokens=2048)

    def _ask(self, prompt):
        m = self.model
        if m.provider == "anthropic":
            r = m.client.messages.create(model=m.name, max_tokens=m.max_tokens,
                                         messages=[{"role": "user", "content": prompt}])
            return "".join(b.text for b in r.content if b.type == "text")
        r = m.client.chat.completions.create(model=m.name, temperature=0, max_tokens=m.max_tokens,
                                             messages=[{"role": "user", "content": prompt}])
        return r.choices[0].message.content

    def localize(self, code, failures=None, evidence=None):
        """failures: list of failing tests (tests variant); evidence: CodeVerify
        evidence dict (evidence variant); neither: code only."""
        text = self._ask(build_prompt(code, failures, evidence))
        return parse_lines(text), text

    def explain(self, code, failures, line):
        text = code.splitlines()[line - 1].strip()
        return self._ask(EXPLAIN_PROMPT.format(numbered=numbered(code), line=line, text=text,
                                               failures=format_failures(failures))).strip()
