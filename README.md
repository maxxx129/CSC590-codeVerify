# CodeVerify

CSC 590 Master's Project, CSUDH. Max Christian.

A system that checks AI generated code and points to the specific lines most
likely to contain the bug, with evidence for why.

## Status (Week 1)

Done:

* HumanEval+ loader (164 problems, base tests plus about 1,000 extra edge case inputs each)
* Sandboxed test runner that records which lines every test executes
* Spectrum based fault localization (Ochiai, Tarantula, DStar)
* Bug injector (mutation) that creates single line bugs with known locations
* Experiment 0: SBFL baseline on injected bugs (results below)
* Model clients for Anthropic, OpenAI, and any local OpenAI compatible server
* Generation and evaluation scripts for the real LLM bug dataset

Next:

1. Generate solutions with 3 to 4 models (needs API keys)
2. Label true bug lines in failing LLM programs
3. Add static analysis, cross model disagreement, and LLM review signals
4. Train the line ranking model and compare against SBFL alone

## Experiment 0 result

392 detected single line bugs injected into 148 HumanEval+ problems,
200 sampled extra inputs per problem plus all base inputs.

| Formula   | Top 1 | Top 3 | Top 5 | Mean rank |
|-----------|------:|------:|------:|----------:|
| Ochiai    | 27.6% | 66.6% | 84.2% | 3.33 |
| Tarantula | 23.2% | 57.7% | 80.1% | 3.83 |
| DStar     | 27.8% | 66.6% | 84.2% | 3.33 |

Ranks use the worst position among tied scores. SBFL gets the bug near the
top but rarely first, mostly because lines inside the same block execute
together and tie. Breaking those ties is the job of the learned ranker.

## Setup

```
pip install -r requirements.txt
python scripts/mutant_baseline.py          # reproduce Experiment 0 (about 9 minutes)
```

The dataset file is already in `data/raw/`. If it is missing, download
`HumanEvalPlus.jsonl.gz` (release v0.1.10) from
github.com/evalplus/humanevalplus_release into `data/raw/`.

## Building the LLM bug dataset

```
export ANTHROPIC_API_KEY=...
export OPENAI_API_KEY=...

python scripts/generate.py --model anthropic:claude-haiku-5-5 --samples 5
python scripts/generate.py --model openai:<model name> --samples 5
python scripts/generate.py --model local:qwen2.5-coder-7b-instruct \
    --base-url http://localhost:8000/v1 --samples 5     # e.g. vLLM on Colab

python scripts/evaluate.py
```

Generation resumes if interrupted. Try `--limit 10` first to check cost.
Weaker and smaller models produce more failing programs, which is what we
want for the dataset, so include at least one small open model.

`evaluate.py` writes `data/evaluated/<model>.jsonl` with pass or fail,
the first failing inputs with actual outputs, and the Ochiai ranking for
every failing program.

## Safety

Generated code runs in a separate Python process with CPU, memory, and time
limits. For the full experiments, run everything inside Docker so generated
code also has no network access and cannot see your files:

```
docker build -t codeverify .
docker run --rm --network none -v "$PWD/data:/app/data" codeverify \
    python scripts/evaluate.py
```

(Generation needs the network, so run `generate.py` outside the
`--network none` container.)

## Layout

```
cv/data.py        load problems, choose test inputs
cv/_worker.py     runs inside the sandbox process, traces executed lines
cv/sandbox.py     process isolation, expected output cache, run_tests()
cv/fl.py          SBFL formulas, ranking, rank_of() metric
cv/mutate.py      single line bug injection
cv/models.py      LLM clients
scripts/          experiments and dataset building
data/raw          HumanEval+ release file
data/results      experiment outputs
```
