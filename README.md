# CodeVerify

CSC 590 Master's Project, CSUDH, Fall 2026
Student: Max Christian
Advisor: Dr. Bin Tang
Committee: Dr. Mohsen Beheshti, Dr. Benyamin Ahmadnia

A system that takes a failing AI generated function and ranks its lines by how
likely each one is to contain the bug, with the evidence behind each ranking.
It works with tests, and also without them, using other generated solutions as
a pseudo oracle.

## Demo video and materials

**Watch the demos and open the report in your browser:** https://maxxx129.github.io/CSC590-codeVerify/

- [Demo video, about 5 minutes](docs/demo/CodeVerify_Demo_Video.mp4): the CodeVerify website running live on three real bugs written by AI models
- [Final demo, about 4 minutes](docs/demo/Final_Demo.mp4): from one program on the website to its row in the results, then the headline numbers, the LLM comparison and the ranker retrained from scratch
- [Demo walkthrough slides (PDF)](docs/demo/CodeVerify_Demo.pdf), also as [PowerPoint](docs/demo/CodeVerify_Demo.pptx)
- [Final report (PDF)](docs/reports/CodeVerify_Report_Max_Christian.pdf)

## Status

Complete. The system, dataset, experiments, and written report are done.

* Benchmark harness on HumanEval+ with sandboxed execution, per test line tracing, and line by line value tracing
* Spectrum based fault localization (Ochiai, Tarantula, DStar)
* Dataset of real LLM bugs: 6,131 unique programs from 8 models (7 from the EvalPlus release plus
  Claude Haiku 5.5), 3,294 bugs labeled automatically by a test verified minimal fix search
* Signals: oracle free pseudo oracle, cross sample line consensus, static analysis (Pylint, mypy, Bandit),
  syntax features
* Learned line ranker (LightGBM, ranking objective), problem grouped cross validation, ablations,
  three leakage settings, paired significance tests
* LLM localization under four conditions (code only, failing tests, CodeVerify evidence, renamed code)
* Cost cascade that sends only uncertain programs to the LLM
* Demo web interface (`app/server.py`)
* Report: `docs/reports/CodeVerify_Report_Max_Christian.pdf`

## Main results

Headline numbers use the strict "leave fix out" pool, which removes every program containing the
labeling fix from the signals.

**CodeVerify against classic fault localization** (single line bugs in programs with 5+ lines, 267 programs)

| System | Needs tests | Top 1 | Top 3 | Top 5 |
|---|---|--:|--:|--:|
| Random order | no | 21.0% | 47.9% | 76.0% |
| Ochiai | yes | 36.3% | 76.4% | 89.5% |
| CodeVerify | yes | 56.2% | 79.4% | 91.8% |
| CodeVerify | no | **56.9%** | 74.2% | 89.1% |

On all 1,149 benchmark programs, Top 1: Ochiai 63.2%, DStar 67.4%, CodeVerify without tests 80.1%.

**CodeVerify and an LLM** (Claude Haiku 5.5, same 1,091 programs)

| System | Top 1 (all) | Top 1 (single line) |
|---|--:|--:|
| Ochiai (tests) | 62.1% | 37.8% |
| CodeVerify, no tests | 79.1% | 48.8% |
| LLM, code only | 86.5% | 67.7% |
| LLM, code only, identifiers renamed | 86.8% | 68.5% |
| LLM, with failing tests | 87.6% | 69.7% |
| **LLM + CodeVerify evidence (no expected outputs)** | **88.2%** | **71.7%** |

* CodeVerify's evidence gives the most accurate system: 46 programs gained and 28 lost against the
  LLM alone (McNemar test, p = 0.047). The gain is small.
* Renaming every identifier does not change the LLM's accuracy (p = 0.80), so it is not relying on
  memorized HumanEval solutions.
* Cascade: sending only CodeVerify's least confident 60% of programs to the LLM gives 86.9%, above the
  LLM on every program (86.5%); with the evidence prompt, 80% of the calls gives 88.3%.
* At least one of CodeVerify and the LLM ranks the bug first on 92.0% of programs.

Ablations: removing consensus, the pseudo oracle, or syntax features each costs 2 to 3 points Top 1;
static analysis adds nothing on this benchmark. Full tables: `data/results/ranker_*.md` and
`data/results/compare_llm_*.md`.

## Dataset

| Model | Unique programs | Pass base tests | Pass base + extra tests | Failing |
|---|--:|--:|--:|--:|
| Claude Haiku 5.5 | 379 | 96.6% | 92.1% | 30 |
| GPT-4 (greedy) | 164 | 88.4% | 80.5% | 32 |
| ChatGPT (greedy) | 164 | 73.2% | 65.2% | 57 |
| StarCoder | 941 | 24.5% | 21.8% | 736 |
| CodeGen 16B | 1,194 | 28.0% | 22.7% | 923 |
| InCoder 6B | 1,168 | 10.3% | 7.5% | 1,080 |
| SantaCoder | 1,065 | 9.1% | 7.4% | 986 |
| Vicuna 13B | 1,056 | 7.4% | 6.5% | 987 |

The GPT-4 and ChatGPT base pass rates match the published EvalPlus numbers exactly. Labels: 3,294
localized bugs (1,787 single line), 1,374 rewrites, 1 unparsable.

## Running it

```
pip install -r requirements.txt

# build the dataset (about 1 hour on 2 cores)
sh scripts/download_samples.sh
python scripts/import_samples.py
python scripts/evaluate.py
python scripts/label.py

# experiments
python scripts/experiment.py --pool all --rebuild-features
python scripts/experiment.py --pool leave_fix_out --rebuild-features
python scripts/experiment.py --pool cross_model --rebuild-features
python scripts/build_evidence.py            # uses data/labeled/prompt_labels, the labels the prompts were built from
python scripts/compare_llm.py --model anthropic:claude-haiku-5-5 --pool leave_fix_out
python scripts/mutant_baseline.py            # Experiment 0

# demo
python app/server.py                         # http://localhost:5000
```

The evaluated programs, traces, labels, features, and trained models are included in
`data/`, so the experiments and the demo run without rebuilding the dataset.

With API keys (`generate.py` and `llm_baseline.py run` only call the API, so they also work on
Windows; everything that executes code needs Linux, WSL, or Docker):

```
python scripts/generate.py --model anthropic:<model> --samples 5
python scripts/dedupe_generations.py data/generations/anthropic__<model>.jsonl
python scripts/evaluate.py && python scripts/label.py
python scripts/llm_baseline.py prepare
python scripts/llm_baseline.py run --model anthropic:<model> --variant code_only   # also tests, evidence, renamed
python scripts/llm_baseline.py score --model anthropic:<model> --variant code_only
CODEVERIFY_EXPLAIN_MODEL=anthropic:<model> python app/server.py   # adds explanations
```

## Safety

Generated code runs in a separate Python process with CPU, memory, and time limits, and
stops after three timed out inputs. For full runs, use Docker with networking disabled:

```
docker build -t codeverify .
docker run --rm --network none -v "$PWD/data:/app/data" codeverify python scripts/evaluate.py
```

## Layout

```
cv/data.py          load problems, choose test inputs
cv/_worker.py       runs inside the sandbox process, traces executed lines and outputs
cv/sandbox.py       process isolation, expected output cache, run_tests()
cv/fl.py            SBFL formulas and ranking
cv/mutate.py        single line bug injection (Experiment 0)
cv/label.py         minimal fix search for bug line labels
cv/static.py        Pylint, mypy and Bandit per line
cv/features.py      per line features, including pseudo oracle and consensus
cv/pipeline.py      end to end analysis of one program (used by the demo)
cv/llm_localize.py  LLM localization prompts (tests, code only, evidence) and explanations
cv/models.py        LLM clients
app/server.py       demo web interface
scripts/build_evidence.py   CodeVerify evidence and renamed code for the LLM experiments
scripts/compare_llm.py      LLM comparison, significance tests, cost cascade
scripts/            dataset building and experiments
data/               dataset, labels, features, trained models, results
docs/               proposal, reports, presentation, progress log
```
