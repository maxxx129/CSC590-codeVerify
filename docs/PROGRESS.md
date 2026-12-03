# Progress Log

CSC 590 Master's Project, CSUDH, Fall 2026. Max Christian.

Weekly record of work completed, results, and next steps, kept for review by
the project advisor and committee.

## Week of October 12, 2026

Work completed:

* Loaded the official HumanEval+ v0.1.10 benchmark (164 problems)
* Built a sandboxed test runner that records which lines each test executes
* Implemented spectrum based fault localization (Ochiai, Tarantula, DStar)
* Built a single line bug injector (mutation) for controlled experiments
* Ran Experiment 0: fault localization on 392 injected bugs across 148 problems
* Built model clients and scripts for generating and evaluating LLM solutions

Results:

Ochiai ranked the true bug line first in 27.6% of cases, in the top 3 in
66.6%, and in the top 5 in 84.2% (mean rank 3.33). Details in README.md.

Next steps:

* Generate solutions with 3 to 4 models and collect failing programs
* Label true bug lines in the failing programs
* Add static analysis and cross model disagreement signals

## Week of November 2, 2026

Work completed:

* Imported 5,752 unique LLM generated programs from 7 models, using the programs
  released with the EvalPlus paper, and tested all of them (4,639 failing)
* Built automatic bug line labeling: the smallest test verified fix taken from
  passing programs for the same problem; 3,233 bugs localized to 1 to 5 lines
* Added static analysis (Pylint, mypy, Bandit), the oracle free pseudo oracle,
  cross sample line consensus, and syntax features
* Trained the LightGBM line ranker with problem grouped cross validation, plus
  baselines, ablations, and two leakage checks
* Built the demo web interface and the direct LLM localization baseline script

Results:

On single line bugs in programs with 5+ executable lines, the oracle free ranker
puts the bug line first 52 to 59% of the time depending on the pool setting,
compared with 41.1% for Ochiai with full tests and 13.7% for random order. Cross
sample consensus is the strongest signal; static analysis adds little. Details
in README.md.

Next steps:

* Add bugs from current models (needs API keys)
* Run the direct LLM localization baseline
* Add the generation uncertainty signal and LLM explanations

## Weeks of November 9 and 16, 2026

Work completed:

* Added Claude Haiku 5.5 as a current model (820 solutions, 379 unique programs) and relabeled
  the full dataset: 3,294 localized bugs
* Fixed a harness issue where long API responses were cut off by the output token limit
* Ran Claude Haiku 5.5 as a direct bug localizer under four conditions on the same 1,091
  programs: code only, failing tests, CodeVerify evidence, and renamed identifiers
* Added line by line value tracing and the CodeVerify evidence prompt, following the execution
  trace approach of Sakura et al. (IEEE Access 2026), suggested by Dr. Tang
* Added the cost cascade analysis and Top 1 significance tests
* Reviewed the two papers suggested by Dr. Tang and added them to the related work
* Wrote the final report (docs/reports)

Results:

* Without tests, CodeVerify ranks the bug first on 56.9% of single line bugs, against 36.3% for
  Ochiai with full tests
* Haiku asked directly is more accurate (86.5% against 79.1% Top 1 on the same programs);
  renaming identifiers does not change this, so it is not memorization
* Haiku with CodeVerify's evidence is the most accurate system (88.2%, p = 0.047 against Haiku
  alone)
* A cascade that calls Haiku only when CodeVerify is unsure matches or beats Haiku alone with
  fewer calls

Next steps:

* Committee review of the report, presentation, and demo
