"""Direct LLM localization (baseline) and explanations of flagged lines.

Baseline: show a model the numbered buggy code and a few failing tests and
ask for the five most suspicious lines, most likely first. This is the
"just ask the LLM" approach the learned ranker is compared against.

Explanation: for lines the ranker flags, ask a model for a short reason,
grounded in the failing inputs, that a developer can check quickly.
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


def parse_lines(text):
    m = re.search(r"\[[\d,\s]*\]", text)
    if not m:
        return [int(x) for x in re.findall(r"\b\d+\b", text)][:5]
    return [int(x) for x in json.loads(m.group(0))][:5]


class LLMLocalizer:
    def __init__(self, spec, base_url=None):
        self.model = Model(spec, base_url=base_url, temperature=0.0, max_tokens=300)

    def _ask(self, prompt):
        m = self.model
        if m.provider == "anthropic":
            r = m.client.messages.create(model=m.name, max_tokens=m.max_tokens, temperature=0,
                                         messages=[{"role": "user", "content": prompt}])
            return "".join(b.text for b in r.content if b.type == "text")
        r = m.client.chat.completions.create(model=m.name, temperature=0, max_tokens=m.max_tokens,
                                             messages=[{"role": "user", "content": prompt}])
        return r.choices[0].message.content

    def localize(self, code, failures):
        text = self._ask(LOCALIZE_PROMPT.format(numbered=numbered(code),
                                                failures=format_failures(failures)))
        return parse_lines(text), text

    def explain(self, code, failures, line):
        text = code.splitlines()[line - 1].strip()
        return self._ask(EXPLAIN_PROMPT.format(numbered=numbered(code), line=line, text=text,
                                               failures=format_failures(failures))).strip()
