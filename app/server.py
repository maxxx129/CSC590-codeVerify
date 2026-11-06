"""CodeVerify demo: paste a solution to a HumanEval problem, see suspicious lines.

Run from the project root:
  python app/server.py            then open http://localhost:5000

Needs the trained models in data/models (created by scripts/experiment.py)
and the evaluated programs in data/evaluated and data/traces (used as the
pool of other solutions for the oracle free mode).
"""
import os
import sys
from pathlib import Path

from flask import Flask, render_template_string, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.pipeline import analyze, problems  # noqa: E402

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CodeVerify</title>
<style>
:root { --bg:#f7f6f2; --panel:#ffffff; --ink:#1d1d1b; --muted:#6b6a64; --line:#e3e1d9;
        --hot:#c2410c; --hot-bg:#fff1e8; --warm-bg:#fdf8ec; --ok:#15803d; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:15px/1.5 "Liberation Serif", "Times New Roman", serif; }
main { max-width:1100px; margin:0 auto; padding:24px 16px 48px; }
h1 { font-size:28px; margin:0 0 4px; }
.sub { color:var(--muted); margin:0 0 20px; }
form { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; }
label { font-weight:bold; display:block; margin:10px 0 4px; }
select, textarea { width:100%; font:13px/1.45 ui-monospace, Menlo, Consolas, monospace;
       border:1px solid var(--line); border-radius:6px; padding:8px; background:#fff; }
textarea { min-height:280px; }
.row { display:flex; gap:16px; flex-wrap:wrap; align-items:center; margin-top:12px; }
button { background:var(--ink); color:#fff; border:0; border-radius:6px; padding:9px 18px;
         font:inherit; cursor:pointer; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:8px;
        padding:16px; margin-top:20px; }
.verdict { font-size:18px; font-weight:bold; }
.ok { color:var(--ok); } .bad { color:var(--hot); }
pre.code { margin:0; overflow-x:auto; font:13px/1.55 ui-monospace, Menlo, Consolas, monospace; }
.ln { display:block; padding:0 8px; white-space:pre; }
.ln .n { color:var(--muted); display:inline-block; width:3.2em; user-select:none; }
.r1 { background:var(--hot-bg); border-left:3px solid var(--hot); }
.r2, .r3 { background:var(--warm-bg); border-left:3px solid #d97706; }
.tag { font-family:inherit; font-size:12px; color:var(--hot); margin-left:12px; }
table { width:100%; border-collapse:collapse; font-size:14px; }
th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top; }
td code { font-size:12.5px; }
.muted { color:var(--muted); }
.grid { display:grid; grid-template-columns: 1.3fr 1fr; gap:20px; }
@media (max-width: 800px) { .grid { grid-template-columns: 1fr; } }
</style></head><body><main>
<h1>CodeVerify</h1>
<p class="sub">Locating bugs in AI generated code. Pick a HumanEval problem, paste a solution,
and CodeVerify ranks the lines most likely to contain the bug.</p>

<form method="post">
  <label for="task">Problem</label>
  <select id="task" name="task" onchange="this.form.code.value=''; this.form.submit()">
  {% for t in tasks %}<option value="{{t}}" {% if t==task %}selected{% endif %}>{{t}}: {{entry[t]}}</option>{% endfor %}
  </select>
  <label for="code">Solution</label>
  <textarea id="code" name="code" spellcheck="false">{{code}}</textarea>
  <div class="row">
    <label style="margin:0;font-weight:normal"><input type="radio" name="mode" value="oracle_free"
      {% if mode=='oracle_free' %}checked{% endif %}> Oracle free (no expected outputs, uses other solutions)</label>
    <label style="margin:0;font-weight:normal"><input type="radio" name="mode" value="oracle"
      {% if mode=='oracle' %}checked{% endif %}> With tests (expected outputs known)</label>
    <button type="submit" name="go" value="1">Analyze</button>
  </div>
</form>

{% if result %}
  {% if result.error %}
  <div class="card bad">{{result.error}}</div>
  {% else %}
  <div class="card">
    {% if result.lines %}
      <div class="verdict bad">Likely buggy: {{result.n_failing}} of {{result.n_tests}} inputs
        {% if mode=='oracle' %}fail{% else %}disagree with the majority of {{result.n_pool}} other solutions{% endif %}</div>
    {% else %}
      <div class="verdict ok">No bug found: the program {{result.verdict}}.</div>
    {% endif %}
  </div>
  {% if result.lines %}
  <div class="grid">
    <div class="card"><pre class="code">{% for l in code_lines %}<span class="ln {{ 'r%d' % rank[loop.index] if loop.index in rank and rank[loop.index] <= 3 else '' }}"><span class="n">{{loop.index}}</span>{{l}}{% if loop.index in rank and rank[loop.index] <= 3 %}<span class="tag">#{{rank[loop.index]}}</span>{% endif %}</span>{% endfor %}</pre></div>
    <div class="card">
      <strong>Most suspicious lines</strong>
      <table><tr><th>#</th><th>Line</th><th>Evidence</th></tr>
      {% for l in result.lines[:5] %}
        <tr><td>{{loop.index}}</td><td>{{l.line}}<br><code>{{l.text.strip()[:60]}}</code></td>
        <td class="muted">{% for k, v in l.evidence.items() %}{{k}}: {{v}}<br>{% endfor %}
        {% if result.static_codes.get(l.line) %}codes: {{ result.static_codes[l.line]|join(', ') }}{% endif %}
        {% if explanations.get(l.line) %}<div style="color:var(--ink);margin-top:4px">{{explanations[l.line]}}</div>{% endif %}
        </td></tr>
      {% endfor %}</table>
    </div>
  </div>
  <div class="card"><strong>Failing inputs</strong>
    <table><tr><th>Input</th><th>Expected</th><th>Got</th></tr>
    {% for f in result.failures %}<tr><td><code>{{f.input}}</code></td><td><code>{{f.expected}}</code></td><td><code>{{f.got}}</code></td></tr>{% endfor %}
    </table></div>
  {% endif %}
  {% endif %}
{% endif %}
</main></body></html>"""


def explain_top(result, k=3):
    """LLM explanations for the top lines, only if an API key is configured."""
    spec = os.environ.get("CODEVERIFY_EXPLAIN_MODEL")
    if not spec or not result.get("lines"):
        return {}
    from cv.llm_localize import LLMLocalizer
    loc = LLMLocalizer(spec)
    out = {}
    for l in result["lines"][:k]:
        try:
            out[l["line"]] = loc.explain(result["code"], result["failures"], l["line"])
        except Exception as e:  # noqa: BLE001
            out[l["line"]] = f"(explanation unavailable: {type(e).__name__})"
    return out


@app.route("/", methods=["GET", "POST"])
def index():
    P = problems()
    tasks = sorted(P, key=lambda t: int(t.split("/")[1]))
    task = request.form.get("task", tasks[0])
    mode = request.form.get("mode", "oracle_free")
    code = request.form.get("code") or P[task]["prompt"] + "    pass\n"
    result, explanations, rank = None, {}, {}
    if request.form.get("go"):
        result = analyze(task, code, mode)
        if not result.get("error"):
            code = result["code"]
            rank = {l["line"]: i for i, l in enumerate(result.get("lines", []), 1)}
            explanations = explain_top(result)
    return render_template_string(PAGE, tasks=tasks, task=task, mode=mode, code=code,
                                  entry={t: P[t]["entry_point"] for t in tasks},
                                  result=result, code_lines=code.splitlines(), rank=rank,
                                  explanations=explanations)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
