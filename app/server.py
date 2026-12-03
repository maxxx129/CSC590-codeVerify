"""CodeVerify demo: paste a solution to a HumanEval problem, see suspicious lines.

Run from the project root:
  python app/server.py            then open http://localhost:5000

Needs the trained models in data/models (created by scripts/experiment.py)
and the evaluated programs in data/evaluated and data/traces (used as the
pool of other solutions for the oracle free mode).

The page shows each step of the analysis (run, vote, clues, rank) with the
numbers that were computed, a plain explanation of every column, and how
classic Ochiai would rank the same lines.
"""
import os
import sys
from pathlib import Path

from flask import Flask, render_template_string, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.pipeline import analyze, problems  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from examples import EXAMPLES  # noqa: E402

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CodeVerify</title>
<style>
:root { --bg:#f6f5f1; --panel:#fff; --ink:#1d1d1b; --muted:#625f57; --line:#e2dfd6;
        --hot:#c2410c; --hot-bg:#fff0e5; --warm-bg:#fdf7e8; --ok:#15803d; --blue:#334e68; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:17px/1.5 "Liberation Serif", "Times New Roman", serif; }
main { max-width:1180px; margin:0 auto; padding:28px 18px 60px; }
h1 { font-size:34px; margin:0; }
h2 { font-size:22px; margin:0 0 6px; }
.sub { color:var(--muted); margin:4px 0 22px; font-size:18px; }
.mono, code, pre, textarea, select { font-family: "Liberation Mono", Consolas, Menlo, monospace; }
.steps { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:22px; }
.step { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px 14px; }
.step b { display:block; font-size:17px; }
.step .n { display:inline-block; width:24px; height:24px; border-radius:12px; background:var(--ink);
           color:#fff; text-align:center; font-size:14px; line-height:24px; margin-right:6px; }
.step p { margin:6px 0 0; font-size:15px; color:var(--muted); }
.card { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; margin-top:18px; }
.card.result h2 .n { display:inline-block; width:28px; height:28px; border-radius:14px; background:var(--hot);
           color:#fff; text-align:center; font-size:16px; line-height:28px; margin-right:8px; }
.explain { color:var(--muted); margin:0 0 12px; font-size:16px; }
label.f { font-weight:bold; display:block; margin:12px 0 4px; }
select, textarea { width:100%; font-size:13.5px; border:1px solid var(--line); border-radius:6px; padding:8px; background:#fff; }
textarea { min-height:300px; line-height:1.45; }
.row { display:flex; gap:18px; flex-wrap:wrap; align-items:center; margin-top:12px; }
.mode { font-size:15.5px; }
.mode small { color:var(--muted); display:block; margin-left:22px; }
button { background:var(--ink); color:#fff; border:0; border-radius:6px; padding:10px 22px;
         font:inherit; cursor:pointer; }
button.ex { background:#fff; color:var(--ink); border:1px solid var(--line); padding:6px 12px; font-size:15px; }
.verdict { font-size:20px; font-weight:bold; margin:0 0 8px; }
.ok { color:var(--ok); } .bad { color:var(--hot); }
table { width:100%; border-collapse:collapse; font-size:15.5px; }
th, td { text-align:left; padding:7px 9px; border-bottom:1px solid var(--line); vertical-align:top; }
th { font-size:14px; color:var(--muted); font-weight:bold; }
td code { font-size:13px; word-break:break-all; }
.bar { display:inline-block; height:10px; background:#d9d6cc; border-radius:5px; width:90px; vertical-align:middle; margin-right:6px; position:relative; }
.bar i { position:absolute; left:0; top:0; bottom:0; background:var(--blue); border-radius:5px; }
.bar.c i { background:var(--hot); }
.grid { display:grid; grid-template-columns: 1fr; gap:18px; }
pre.code { background:#fbfaf7; border:1px solid var(--line); border-radius:6px; padding:8px 0; }
pre.code { margin:0; overflow-x:auto; font-size:13.5px; line-height:1.6; }
.ln { display:block; padding:0 8px; white-space:pre; }
.ln .n { color:var(--muted); display:inline-block; width:2.6em; user-select:none; }
.r1 { background:var(--hot-bg); border-left:4px solid var(--hot); }
.r2, .r3 { background:var(--warm-bg); border-left:4px solid #d97706; }
.tag { font-family:"Liberation Serif", serif; font-size:13px; color:var(--hot); margin-left:10px; font-weight:bold; }
.why { color:var(--ink); font-size:15px; margin-top:3px; }
.cmp { background:#f1f4f8; border-left:4px solid var(--blue); padding:12px 14px; margin-top:14px; border-radius:4px; }
.legend dt { font-weight:bold; margin-top:8px; } .legend dd { margin:2px 0 0 0; color:var(--muted); }
.stats { display:flex; gap:26px; flex-wrap:wrap; margin:4px 0 0; }
.stats div b { display:block; font-size:26px; }
.stats div span { color:var(--muted); font-size:14.5px; }
footer { color:var(--muted); font-size:14.5px; margin-top:26px; }
@media (max-width: 860px) { .grid, .steps { grid-template-columns: 1fr; } }
</style></head><body><main>
<h1>CodeVerify</h1>
<p class="sub">Finds the line most likely to contain the bug in AI generated Python code, without needing the correct answers.</p>

<div class="steps">
  <div class="step"><b><span class="n">1</span>Run</b><p>Your code runs safely on about 200 inputs in a separate, limited process. Every executed line is recorded.</p></div>
  <div class="step"><b><span class="n">2</span>Vote</b><p>30 to 40 other AI written solutions to the same problem were run on the same inputs. Their majority answer is used as the expected answer.</p></div>
  <div class="step"><b><span class="n">3</span>Collect clues</b><p>For every line: does it run on the inputs where your code disagrees? How many other solutions wrote the same line? Any analyzer warnings?</p></div>
  <div class="step"><b><span class="n">4</span>Rank</b><p>A trained ranking model (LightGBM) combines 34 clues per line and puts the most suspicious line first.</p></div>
</div>

<form method="post" class="card">
  <div class="row" style="margin-top:0">
    <span class="muted">Load a real buggy example:</span>
    {% for e in examples %}<button class="ex" type="submit" name="example" value="{{e.key}}">{{e.label}}</button>{% endfor %}
  </div>
  <label class="f" for="task">Problem</label>
  <select id="task" name="task" onchange="this.form.code.value=''; this.form.submit()">
  {% for t in tasks %}<option value="{{t}}" {% if t==task %}selected{% endif %}>{{t}}: {{entry[t]}}</option>{% endfor %}
  </select>
  <label class="f" for="code">AI generated solution</label>
  <textarea id="code" name="code" spellcheck="false">{{code}}</textarea>
  <div class="row">
    <label class="mode"><input type="radio" name="mode" value="oracle_free" {% if mode=='oracle_free' %}checked{% endif %}>
      <b>Oracle free</b> (realistic)<small>No correct answers given. The other AI solutions vote on what the answer should be.</small></label>
    <label class="mode"><input type="radio" name="mode" value="oracle" {% if mode=='oracle' %}checked{% endif %}>
      <b>With tests</b><small>Uses the benchmark's correct answers, like classic fault localization.</small></label>
    <button type="submit" name="go" value="1">Analyze</button>
  </div>
</form>

{% if result %}
  {% if result.error %}
  <div class="card bad">{{result.error}}</div>
  {% else %}

  <div class="card result">
    <h2><span class="n">1</span>Ran the code</h2>
    <div class="stats">
      <div><b>{{result.n_tests}}</b><span>inputs run in the sandbox</span></div>
      <div><b>{{result.n_lines}}</b><span>executable lines traced</span></div>
      {% if mode=='oracle_free' %}<div><b>{{result.n_pool}}</b><span>other AI solutions voting</span></div>{% endif %}
      <div><b>{{result.seconds}} s</b><span>analysis time</span></div>
    </div>
  </div>

  <div class="card result">
    <h2><span class="n">2</span>{% if mode=='oracle_free' %}Compared with the other solutions{% else %}Checked against the correct answers{% endif %}</h2>
    {% if result.lines %}
      <p class="verdict bad">Likely buggy: {{result.n_failing}} of {{result.n_tests}} inputs
        {% if mode=='oracle' %}give a wrong answer{% else %}disagree with the majority of the {{result.n_pool}} other solutions{% endif %}.</p>
      {% if mode=='oracle_free' %}
      <p class="explain">Nobody gave the correct answers. On the inputs below, most of the other AI solutions agree on one answer and this code returns something different, so it is probably wrong there. These are treated as the <b>failing inputs</b> in the next step.</p>
      <table><tr><th>Input</th><th>Majority answer of other solutions</th><th>How many agree</th><th>This code returned</th></tr>
      {% for f in result.failures %}<tr><td><code>{{ f.input if f.input|length <= 60 else f.input[:57] ~ "..." }}</code></td><td><code>{{f.majority}}</code></td>
        <td><span class="bar"><i style="width:{{f.share}}%"></i></span>{{f.share}}%</td><td><code class="bad">{{f.got}}</code></td></tr>{% endfor %}
      </table>
      {% else %}
      <p class="explain">These inputs return a different value than the benchmark's correct answer. They are the <b>failing inputs</b> in the next step.</p>
      <table><tr><th>Input</th><th>Correct answer</th><th>This code returned</th></tr>
      {% for f in result.failures %}<tr><td><code>{{ f.input if f.input|length <= 60 else f.input[:57] ~ "..." }}</code></td><td><code>{{f.expected}}</code></td><td><code class="bad">{{f.got}}</code></td></tr>{% endfor %}
      </table>
      {% endif %}
      {% if result.n_failing > result.failures|length %}<p class="explain" style="margin-top:8px">Showing {{result.failures|length}} of {{result.n_failing}}.</p>{% endif %}
    {% else %}
      <p class="verdict ok">No bug found: the program {{result.verdict}}.</p>
    {% endif %}
  </div>

  {% if result.lines %}
  <div class="card result">
    <h2><span class="n">3</span>Ranked the lines</h2>
    <p class="explain">For every line, CodeVerify counts how often it runs on failing and passing inputs and how many other solutions wrote the same line, then the trained model scores it. The top three lines are highlighted in the code.</p>
    <div class="grid">
      <div><pre class="code">{% for l in code_lines %}<span class="ln {{ 'r%d' % rank[loop.index] if loop.index in rank and rank[loop.index] <= 3 else '' }}"><span class="n">{{loop.index}}</span>{{l}}{% if loop.index in rank and rank[loop.index] <= 3 %}<span class="tag">#{{rank[loop.index]}}</span>{% endif %}</span>{% endfor %}</pre></div>
      <div>
      <table><tr><th>#</th><th>Line</th><th>Runs on failing inputs</th><th>Runs on passing inputs</th><th>Other solutions with this line</th><th>Ochiai rank</th></tr>
      {% for l in result.lines[:5] %}
        <tr><td><b>{{loop.index}}</b></td><td><b>{{l.line}}</b></td>
        <td>{{l.ef}} of {{result.F}}</td><td>{{l.ep}} of {{result.P}}</td>
        <td><span class="bar c"><i style="width:{{(100*l.consensus)|round|int}}%"></i></span>{{(100*l.consensus)|round|int}}%</td>
        <td>{{l.ochiai_rank}}{% if l.ochiai_tied %} <span class="muted">(tied with {{l.ochiai_tied|join(', ')}})</span>{% endif %}</td></tr>
        <tr><td></td><td colspan="5"><code>{{l.text.strip()[:70]}}</code><div class="why">{{why[l.line]}}</div>
          {% if explanations.get(l.line) %}<div class="why"><i>{{explanations[l.line]}}</i></div>{% endif %}</td></tr>
      {% endfor %}</table>
      </div>
    </div>
    <div class="cmp"><b>Compared with classic fault localization.</b> {{cmp}}</div>
  </div>

  <div class="card legend">
    <h2>How to read the table</h2>
    <dl>
      <dt>Runs on failing inputs</dt><dd>How many of the failing inputs from step 2 executed this line. A bug line has to run when the program goes wrong, so a high number is suspicious.</dd>
      <dt>Runs on passing inputs</dt><dd>How many of the other inputs executed this line. A line that also runs on many correct inputs is less suspicious.</dd>
      <dt>Other solutions with this line</dt><dd>The share of the other AI solutions that contain exactly the same line (after removing comments and formatting). A line nobody else wrote is where this program went its own way. This is the strongest clue: 33% of the model's total feature importance.</dd>
      <dt>Ochiai rank</dt><dd>Where the classic method, Ochiai, would put this line using only the two run counts. Lines that always run together get the same Ochiai score, so Ochiai cannot tell them apart.</dd>
      <dt>#</dt><dd>CodeVerify's rank: the trained LightGBM model combines all 34 clues per line (run counts, other solutions, analyzer warnings, statement type, position) into one score.</dd>
    </dl>
  </div>
  {% endif %}
  {% endif %}
{% endif %}
<footer>Runs fully offline on this computer; no AI model is called. The other solutions were generated in advance by eight models (GPT-4, ChatGPT, Claude Haiku 5.5, StarCoder, CodeGen, InCoder, SantaCoder, Vicuna) for the 164 HumanEval+ problems.</footer>
</main></body></html>"""


def why_line(l, F):
    """One plain sentence explaining the evidence for a line."""
    parts = []
    if F and l["ef"] == F:
        parts.append("runs on every failing input")
    elif l["ef"]:
        parts.append(f"runs on {l['ef']} of {F} failing inputs")
    else:
        parts.append("does not run on any failing input")
    c = round(100 * l["consensus"])
    if c == 0:
        parts.append("no other solution wrote this exact line")
    elif c <= 10:
        parts.append(f"only {c}% of other solutions wrote it this way")
    elif c >= 60:
        parts.append(f"most other solutions ({c}%) have the same line, so it is probably correct")
    else:
        parts.append(f"{c}% of other solutions have the same line")
    if l["static_n"]:
        parts.append(f"{l['static_n']} analyzer warning(s)")
    s = "; ".join(parts)
    return s[0].upper() + s[1:] + "."


def compare_text(result):
    lines = result["lines"]
    top = lines[0]
    och_first = sorted(lines, key=lambda l: (l["ochiai_rank"], l["line"]))
    first = [l["line"] for l in och_first if l["ochiai_rank"] == 1]
    msg = (f"Using the same failing inputs, Ochiai would put line{'s' if len(first) > 1 else ''} "
           f"{', '.join(map(str, first))} first{' (tied)' if len(first) > 1 else ''}. ")
    def join(a):
        a = [str(x) for x in a]
        return ", ".join(a[:-1]) + " and " + a[-1] if len(a) > 1 else a[0]
    if top["ochiai_rank"] == 1 and len(first) == 1:
        msg += f"Both methods agree on line {top['line']}."
    elif top["ochiai_rank"] == 1:
        msg = (f"Classic Ochiai cannot choose between lines {join(first)}: they get exactly the same score, "
               f"because they run on the same inputs. CodeVerify puts line {top['line']} first.")
    elif top["ochiai_tied"]:
        msg += (f"Ochiai puts CodeVerify's top line {top['line']} in position {top['ochiai_rank']} and gives it exactly "
                f"the same score as line{'s' if len(top['ochiai_tied']) > 1 else ''} "
                f"{join(top['ochiai_tied'])}, because they run on the same inputs. "
                f"The other solutions are what separate them.")
    else:
        msg += f"Ochiai ranks CodeVerify's top line {top['line']} at position {top['ochiai_rank']}."
    return msg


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
    ex = next((e for e in EXAMPLES if e["key"] == request.form.get("example")), None)
    if ex:
        task, code = ex["task"], ex["code"]
    result, explanations, rank, why, cmp = None, {}, {}, {}, ""
    if request.form.get("go") or ex:
        result = analyze(task, code, mode)
        if not result.get("error"):
            code = result["code"]
            rank = {l["line"]: i for i, l in enumerate(result.get("lines", []), 1)}
            if result.get("lines"):
                why = {l["line"]: why_line(l, result["F"]) for l in result["lines"][:5]}
                cmp = compare_text(result)
            explanations = explain_top(result)
    return render_template_string(PAGE, tasks=tasks, task=task, mode=mode, code=code,
                                  entry={t: P[t]["entry_point"] for t in tasks},
                                  result=result, code_lines=code.splitlines(), rank=rank,
                                  explanations=explanations, why=why, cmp=cmp, examples=EXAMPLES)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
