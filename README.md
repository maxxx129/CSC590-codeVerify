# CodeVerify

CSC 590 Master's Project, CSUDH, Fall 2026
Student: Max Christian
Advisor: Dr. Bin Tang
Committee: Dr. Mohsen Beheshti, Dr. Benyamin Ahmadnia

A system that takes a failing AI generated function and ranks its lines by how
likely each one is to contain the bug, with the evidence behind each ranking.
It works with tests, and also without them, using other generated solutions as
a pseudo oracle.

## Status

Done:

* Benchmark harness on HumanEval+ with sandboxed execution and per test line tracing
* Spectrum based fault localization (Ochiai, Tarantula, DStar)
* Dataset of real LLM bugs: 5,752 unique programs from 7 models, 4,639 failing
* Automatic bug line labeling by searching for the smallest test verified fix
* Signals: static analysis (Pylint, mypy, Bandit), oracle free pseudo oracle,
  cross sample line consensus, statement level syntax features
* Learned line ranker (LightGBM, ranking objective), evaluated with problem grouped
  cross validation, baselines, ablations, and leakage checks
* Demo web interface (`app/server.py`)
* Direct LLM localization baseline script (needs an API key to run)

Next:

1. Add bugs from current models (`generate.py`, needs API keys): only 27 benchmark
   programs come from GPT-4 and ChatGPT, the strongest models in the dataset
2. Run the direct LLM localization baseline (`llm_baseline.py`)
3. Generation uncertainty signal from an open model's token probabilities
4. LLM explanations of flagged lines in the demo
5. Final report and presentation

## Dataset

Programs come from the public release of the EvalPlus paper (Liu et al., NeurIPS 2023),
which published every program it evaluated. For each model and problem, exact duplicates
are removed and the 8 most frequent unique programs are kept.

| Model | Programs | Pass base tests | Pass base + extra tests | Failing |
|---|--:|--:|--:|--:|
| GPT-4 (greedy) | 164 | 88.4% | 80.5% | 32 |
| ChatGPT (greedy) | 164 | 73.2% | 65.2% | 57 |
| StarCoder | 941 | 24.5% | 21.8% | 736 |
| CodeGen 16B | 1,194 | 28.0% | 22.7% | 923 |
| InCoder 6B | 1,168 | 10.3% | 7.5% | 1,080 |
| SantaCoder | 1,065 | 9.1% | 7.4% | 986 |
| Vicuna 13B | 1,056 | 7.4% | 6.5% | 987 |

The base pass rates for GPT-4 and ChatGPT match the published EvalPlus numbers
exactly, which confirms the harness. Rates for the sampled models are per unique
program, so they are lower than per sample pass@1. The extra tests are a fixed
sample of 200 of the HumanEval+ inputs per problem, so slightly fewer bugs are
caught than with the full set.

**Labeling.** For each failing program, the passing programs for the same problem
(from any model, plus the reference solution) are diffed against it, and the smallest
subset of diff hunks that makes it pass every test is found. The buggy lines touched by
that fix are the labels. All code is normalized with `ast.unparse` first, so comments
and formatting do not count as edits.

| Category | Programs |
|---|--:|
| Localized (fix touches 1 to 5 lines) | 3,233 |
| Rewrite (larger fix or none found) | 1,405 |
| Unparsable after normalization | 1 |

Among localized bugs, 1,761 are single line, and 91% of fixes replace existing lines
rather than add missing code.

## Results

Evaluation: 5 fold cross validation grouped by problem, with deterministic training so reruns give identical numbers, so the ranker is never tested on
a problem it trained on. Ties between equal scores are broken randomly with the same seed
for every method. Only programs with at least 5 executable lines are used, because in
shorter programs even a random order finds the bug almost immediately.

**Main result: single line bugs in programs with 5+ executable lines (248 programs)**

| System | Needs tests | Top 1 | Top 3 | Top 5 | EXAM |
|---|---|--:|--:|--:|--:|
| Random order | no | 13.7% | 44.4% | 71.8% | 57.5% |
| Ochiai | yes | 41.1% | 75.8% | 87.1% | 35.3% |
| Ochiai with pseudo oracle | no | 27.4% | 61.3% | 83.1% | 44.4% |
| CodeVerify ranker | yes | 56.5% | 75.4% | 91.9% | 30.4% |
| CodeVerify ranker | no | 58.9% | 77.0% | 91.1% | 31.8% |

**All localized bugs in programs with 5+ executable lines (1,113 programs)**

| System | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|
| Random order | 50.8% | 81.7% | 92.3% | 33.1% |
| Ochiai (tests) | 64.4% | 91.1% | 96.9% | 25.2% |
| DStar (tests) | 68.8% | 91.6% | 97.0% | 24.3% |
| Ochiai (pseudo oracle) | 60.4% | 87.9% | 96.0% | 27.7% |
| CodeVerify (tests) | 82.2% | 93.1% | 98.1% | 21.3% |
| CodeVerify (oracle free) | 84.0% | 93.4% | 97.6% | 21.4% |

Random order scores high here because many labels cover several lines of a short
program. The single line table above is the fairer comparison.

**Leakage checks.** Labels come from passing programs in the same pool that the consensus
signal uses, so the ranker could partly relearn the labeling. Two stricter settings
were run:

| Pool setting | Oracle free Top 1 (all) | Oracle free Top 1 (single line) |
|---|--:|--:|
| All other programs | 84.0% | 58.9% |
| Leave fix out (drop programs containing the fix) | 80.3% | 53.6% |
| Cross model (drop programs from the same model) | 80.6% | 52.4% |

Results drop by a few points but the main finding holds: without any tests, the ranker
beats test based Ochiai by about 11 points Top 1 on single line bugs. The strict
settings should be treated as the headline numbers.

**Ablations (oracle free ranker, all bugs, Top 1).** Removing cross sample consensus
costs the most (84.0% to 78.9%), then syntax features (79.5%), then the pseudo oracle
(81.6%). Static analysis adds almost nothing on this benchmark (83.8% without it);
most warnings in generated code are not about the functional bug.

**Other findings**

* The pseudo oracle flags the program as wrong on at least one input in 89 to 93% of
  failing programs, without any expected outputs.
* Bugs written by LLMs localize very differently from injected bugs. On mutants,
  Ochiai ranked the bug first 27.6% of the time (Experiment 0); on LLM bugs the picture
  depends heavily on program length and bug size.

Full tables: `data/results/ranker_*.md`.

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
python scripts/mutant_baseline.py            # Experiment 0

# demo
python app/server.py                         # http://localhost:5000
```

The evaluated programs, traces, labels, features, and trained models are included in
`data/`, so the experiments and the demo run without rebuilding the dataset.

With API keys:

```
python scripts/generate.py --model anthropic:<model> --samples 5
python scripts/evaluate.py && python scripts/label.py
python scripts/llm_baseline.py --model anthropic:<model> --n 300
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
cv/llm_localize.py  direct LLM localization baseline and explanations
cv/models.py        LLM clients
app/server.py       demo web interface
scripts/            dataset building and experiments
data/               dataset, labels, features, trained models, results
docs/               proposal, reports, presentation, progress log
```
