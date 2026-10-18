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
