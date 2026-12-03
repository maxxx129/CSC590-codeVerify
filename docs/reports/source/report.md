%title CodeVerify: Locating Bugs in AI Generated Code Using Fault Localization and Learned Line Ranking
%subtitle CSC 590 Master's Project Report
%line Max Christian
%line Master of Science in Computer Science
%line Department of Computer Science, California State University, Dominguez Hills
%line Fall 2026
%line
%line Faculty advisor: Dr. Bin Tang
%line Committee members: Dr. Mohsen Beheshti, Dr. Benyamin Ahmadnia

[[PAGEBREAK]]

# Abstract

Large language models now write a large share of new code, and the bugs in that code are hard to spot because the code looks clean and plausible. Tests can tell a developer that a function is wrong, but not where. This project builds CodeVerify, a system that ranks the lines of a failing AI generated function by how likely each one is to contain the bug. CodeVerify combines spectrum based fault localization with two signals designed for AI generated code: a pseudo oracle, which uses the majority output of other generated solutions in place of expected outputs, and cross sample consensus, which measures how many other solutions contain the same line. A gradient boosted ranking model combines these with static analysis and syntax features. To evaluate it, I built a dataset of 3,294 bugs written by eight language models on the HumanEval+ benchmark, labeling each bug line automatically by searching for the smallest test verified fix. On single line bugs, CodeVerify ranks the true bug line first 56.9% of the time without any tests or expected outputs, against 36.3% for the standard Ochiai technique that requires tests. A current LLM, Claude Haiku 5.5, asked directly is more accurate on this benchmark (86.5% against 79.1% Top 1 on the same programs), and renaming every identifier did not change its accuracy, so it does not depend on recognizing well known benchmark code. Giving the LLM CodeVerify's execution evidence, which needs no expected outputs, produced the most accurate system in the study (88.2%), a small gain that is at the edge of statistical significance. A cascade that sends only the programs CodeVerify is least confident about to the LLM matched the LLM's accuracy while calling it on fewer programs.

[[PAGEBREAK]]

[[TOC]]

[[SECTION]]

# 1. Introduction

AI coding assistants are now part of everyday software development. They produce working code quickly, but they also produce code that is wrong in ways that are easy to miss: an off by one boundary, a misread requirement, a special case that is silently dropped. Because the code is fluent and well formatted, a reviewer cannot rely on the usual signs of careless work. When a test fails, the developer still has to find which line is wrong, and that search is where much of the review time goes.

Fault localization is the research area that studies this search. Classic techniques such as Tarantula [1], Ochiai [2] and DStar [3] run the test suite, record which lines each test executes, and score each line by how often failing tests run through it compared with passing tests. They work without understanding the code, but they need a test suite with expected outputs, and they often cannot separate lines that always execute together. Recent work uses large language models to localize bugs directly [6, 7, 8], and new studies show that runtime information helps these models [13] while large real codebases remain hard for them [14].

Most of this work was developed and evaluated on bugs written by people, mainly from Defects4J [16]. Bugs in AI generated code are different [9, 10, 20], and AI generated code also comes with an opportunity that human code does not: it is cheap to generate several independent solutions to the same problem. Those other solutions can serve as evidence. If most of them return a different answer on some input, the program is probably wrong on that input, even when no expected output is known. If a line appears in no other solution, it is more suspicious than a line that appears in most of them.

This project asks whether these signals help locate bugs in AI generated code, and how the result compares with simply asking a current LLM. Specifically:

1. **RQ1.** How well does a learned ranker that combines execution, consensus, static and syntax signals locate bugs in LLM generated code, compared with classic spectrum based fault localization?
2. **RQ2.** Can it work without any test oracle, using other generated solutions as a pseudo oracle?
3. **RQ3.** Which signals matter, and are the results robust to leakage between the labels and the signals?
4. **RQ4.** How does it compare with asking a current LLM directly, with and without test information?
5. **RQ5.** Does giving the LLM CodeVerify's execution evidence improve the LLM's accuracy?
6. **RQ6.** How much of the LLM's accuracy depends on recognizing well known benchmark code?
7. **RQ7.** Can CodeVerify reduce how often an expensive LLM must be called?

The contributions are:

* CodeVerify, a working system: sandboxed execution with per test line tracing, spectrum based fault localization, a pseudo oracle and consensus signals built from other generated solutions, a learned line ranker, an LLM evidence prompt, and a demo web interface.
* A dataset of real bugs in AI generated code from eight models, with bug lines labeled automatically by a test verified minimal fix search, and the scripts to rebuild it.
* A careful evaluation with problem grouped cross validation, two leakage checks, ablations, paired significance tests, and a direct comparison with a current LLM under several conditions.

## 1.1 Why this problem is worth solving

Three ideas from computer science meet in this project.

**An old idea becomes practical.** In the 1980s, N version programming proposed writing several independent versions of the same program and letting them vote, so that a fault in one version is outvoted by the others [22]. Knight and Leveson showed that it worked poorly in practice [23]: independent teams made the same mistakes more often than expected, and writing many versions by hand was very expensive. With LLMs, extra versions cost almost nothing, and they come from different models. This project tests whether a vote among generated programs is now good enough to stand in for the correct answers.

**It addresses the test oracle problem.** Knowing the correct output for an input is one of the hardest problems in software testing [24]. Almost every fault localization technique assumes that someone already wrote the expected outputs. A developer who asks an AI assistant for a function usually has none. CodeVerify needs no expected outputs, and the results show that its oracle free version is as accurate as the version with real tests.

**It works around a limit of classic fault localization.** Spectrum based techniques score a line only from how many failing and passing tests execute it. Lines that always execute together get the same score, whatever formula is used (Section 3.4). The consensus signal adds information from outside the program and breaks these ties.

# 2. Background and Related Work

## 2.1 Spectrum based fault localization

Spectrum based fault localization (SBFL) scores each program element from four counts: the number of failing tests that execute it, the number of passing tests that execute it, and the corresponding counts for tests that do not. Tarantula [1] compares the share of failing tests that cover a line with the share of passing tests that do. Ochiai [2], borrowed from molecular biology, divides the failing coverage by the geometric mean of the total failing tests and the total tests covering the line, and is a common default. DStar [3] raises the failing coverage to a power to sharpen the ranking. A survey by Wong et al. [19] covers the wider family. A known weakness is ties: statements in the same basic block always execute together, so they always receive the same score.

## 2.2 Learning to combine signals

DeepFL [4] and the study by Zou et al. [5] showed that combining several families of localization signals with a learned model beats any single technique. CodeVerify follows this idea. It uses a gradient boosted ranking model, LightGBM [17] with a LambdaRank objective [18], which learns to order the lines within each program rather than to classify each line on its own.

## 2.3 LLM based fault localization

LLMAO [6] trains a small adapter on top of a code language model to localize bugs without running tests. AutoFL [7] lets an LLM explore the code and explain its localization. Bug Attention Probe [8] reads the attention of an LLM to find buggy lines. LDB [12] debugs generated code by having an LLM check runtime values block by block, with the goal of repairing the code rather than ranking lines.

Two recent papers are especially close to this project. Sakura et al. [13] added line by line execution traces, with variable values and branches, to the prompt of LLM based fault localization on 95 single line Java bugs from Defects4J. The traces improved mean reciprocal rank for all three models they tested, improving the ranking for 26 to 35% of bugs and degrading it for 9 to 13%. FaultLoc [14] is a benchmark of 900 real security vulnerabilities in large C and C++ projects. Even the best coding agents recovered only about 37% of the true buggy lines, and multi site bugs were much harder. FaultLoc also tested for memorization by removing the code entirely and found that scores roughly halved.

## 2.4 Bugs in AI generated code

Tambon et al. [9] built a taxonomy of bugs in LLM generated code, and Wang et al. [20] analyzed the characteristics of code generation errors. A survey by Gao et al. [10] of 72 studies found functional bugs to be the most common kind. These studies describe the bugs but do not propose ways to localize them. CodeT [21] used agreement between generated solutions and generated tests to pick correct solutions, which is the same intuition the pseudo oracle in this project uses for a different purpose.

## 2.5 Benchmark

HumanEval [15] has 164 hand written Python problems, each with a function signature, a docstring, and a small test suite. HumanEval+ [11] adds about a thousand extra test inputs per problem, which catch many bugs the original tests miss. The EvalPlus authors also released every program their paper evaluated, which this project uses as a source of real LLM bugs.

## 2.6 Gap

The localization work above was developed and evaluated on bugs written by people, uses a test oracle, and does not use the signals that exist only because several solutions can be sampled. In the work I reviewed, no study localizes bugs in LLM generated code at the line level using cross model disagreement and consensus, without a reference oracle, and compares the result with a current LLM. That is the gap this project addresses.

# 3. System Design and Implementation

This chapter describes how CodeVerify is built and how it computes its results: the architecture, the algorithms with their formulas and pseudocode, the data structures, the computational cost of each stage, and the demo application. Given a failing function and the problem it is meant to solve, CodeVerify outputs a ranking of the function's executable lines, most suspicious first, with the evidence behind each line.

## 3.1 Architecture overview

CodeVerify has two parts (Figure 1). The offline part runs once: it executes every generated program, labels the bug lines, extracts features and trains the ranker, and stores the results. The online part analyzes a single new program in a few seconds, using the stored pool of other programs and the trained model. The system is written in Python, about 2,800 lines in total, and is organized into the modules in Table 1.

[[IMAGE fig/arch.png|6.3]]

Figure: Figure 1. CodeVerify architecture. Dashed arrows show stored data used by the online analysis.

Caption: Table 1. Modules of the implementation

| Module | Responsibility |
|---|---|
| cv/data.py | Loads HumanEval+ problems and selects the test inputs for each problem |
| cv/sandbox.py, cv/_worker.py | Runs untrusted code in a limited subprocess and traces executed lines |
| cv/fl.py | Executable line extraction, spectrum counts, Ochiai, Tarantula, DStar |
| cv/features.py | Pseudo oracle, consensus, and the 34 features of every line |
| cv/static.py | Batched Pylint, mypy and Bandit runs, warnings mapped to lines |
| cv/label.py | AST normalization, line diff hunks, minimal fix search |
| cv/pipeline.py | End to end analysis of one program, used by the demo |
| cv/llm_localize.py | LLM prompts for the four LLM conditions |
| scripts/*.py | Evaluation, labeling, experiments, LLM runs, statistics |
| app/server.py | Flask web demo |

The main libraries are LightGBM for the ranker, pandas and NumPy for feature tables, scikit-learn for grouped cross validation, Flask for the web demo, and the Anthropic and OpenAI client libraries for the LLM experiments.

## 3.2 Program normalization

Every program is first normalized by parsing it into an abstract syntax tree (AST) with Python's ast module and printing it back with ast.unparse. This removes comments, blank lines and formatting differences, so two programs that differ only in spacing or quote style become identical text. Normalization is used in three places: to deduplicate programs, to compare lines across programs for the consensus signal, and to compute line diffs for labeling. A program that does not parse is reported as unparsable.

The candidate lines of a program are its executable statements, found by walking the AST. Docstrings, bare constants and def lines are excluded, because they cannot hold a functional bug.

## 3.3 Sandboxed execution and line tracing

Generated code is untrusted, so it never runs inside the main process. For each program, CodeVerify writes a job file (the code, the entry point and the inputs) to a temporary directory and starts a fresh, isolated Python interpreter (python -I) on a separate worker script. Before the worker starts, the operating system limits are set with Linux resource.setrlimit: 60 seconds of CPU time and 1 GB of address space. The worker runs in its own session (os.setsid), inside a throwaway working directory, with a wall clock timeout on the whole process. Inside the worker, each input has its own time limit set with a SIGALRM interval timer (1 to 2 seconds), and after three inputs time out the remaining inputs are skipped, since the program is probably stuck in a loop. Anything the program prints is captured so it cannot interfere with the results. For full runs, the whole pipeline runs in a Docker container with networking disabled.

Line coverage is recorded with Python's tracing interface, sys.settrace. The program is compiled under a special file name, and the trace function only records events from frames with that file name, so library code is ignored. Each time the interpreter is about to run a new line of the program, it raises a line event and the tracer adds that line number to a set. The result for each input is a small record:

```
{ "passed": False, "out": "True", "got": "True", "lines": [11, 12, 13, 14] }
```

where out is a canonical text form of the return value (floats rounded to six decimals so tiny numeric differences do not count as different answers), and lines is the set of executed line numbers. When expected outputs are known, outputs are compared with the tolerance rules of EvalPlus. A second worker mode records the values of local variables that change after each executed line, for one input. This is used only for the LLM evidence prompt (Section 3.11).

Each problem has a median of 207 inputs: the HumanEval base inputs plus 200 inputs sampled from the HumanEval+ extra inputs with a fixed seed. Across the 6,131 programs this is about 1.27 million traced function calls.

## 3.4 Spectrum based fault localization

From the traces, CodeVerify builds the program spectrum. For a line *s*, let *e_f* and *e_p* be the number of failing and passing inputs that execute *s*, and *n_f* and *n_p* the number of failing and passing inputs that do not. Three standard formulas turn these counts into a suspiciousness score:

* Ochiai [2]: *e_f* / √((*e_f* + *n_f*) × (*e_f* + *e_p*))
* Tarantula [1]: (*e_f* / F) / ((*e_f* / F) + (*e_p* / P)), where F and P are the total failing and passing inputs
* DStar [3] with exponent 2: *e_f*² / (*e_p* + *n_f*)

All three only depend on the four counts. This creates a fundamental limit: lines in the same basic block execute on exactly the same inputs, so they have identical counts and every formula gives them the same score. No formula built from the spectrum can separate them. Table 2 shows this on a real bug from the dataset.

Caption: Table 2. Spectrum counts for a StarCoder solution to HumanEval/0 (2 failing and 205 passing inputs; the bug is line 13)

| Line | Code | e_f | e_p | Ochiai | Others with this line |
|---|---|--:|--:|--:|--:|
| 11 | for i in range(len(numbers)): | 2 | 205 | 0.0983 | 32% |
| 12 | for j in range(i + 1, len(numbers)): | 2 | 204 | 0.0985 | 29% |
| 13 | if abs(numbers[i] - numbers[j]) <= threshold: | 2 | 204 | 0.0985 | 0% |
| 14 | return True | 2 | 177 | 0.1057 | 77% |
| 15 | return False | 0 | 28 | 0.0000 | 81% |

Ochiai ranks line 14 first, because return True runs on fewer passing inputs, and it ties lines 12 and 13 exactly. The bug, a <= where the problem asks for <, is on line 13. The last column is the consensus signal of Section 3.6: no other solution contains line 13, which separates it from every other line. Figure 2 shows the same example as CodeVerify scores it.

[[IMAGE fig/example.png|6.3]]

Figure: Figure 2. The example of Table 2. Ochiai ties lines 12 and 13; consensus separates them, and the oracle free ranker scores the bug line highest.

## 3.5 Pseudo oracle

The spectrum needs to know which inputs fail, which normally requires expected outputs. A developer using an AI assistant usually has none. This is the test oracle problem, a long standing problem in software testing [24]. CodeVerify replaces the oracle with a vote among the other generated solutions to the same problem, an idea related to N version programming [22] and differential testing [26].

Let the pool Q be the other programs for the same problem, all run on the same inputs. For each input *x*, the pseudo expected output is the most common output in the pool, and its agreement is the share of the pool that gives it:

* *m*(*x*) = the most common value of *q*(*x*) over *q* in Q
* *a*(*x*) = |{*q* in Q : *q*(*x*) = *m*(*x*)}| / |Q|

An input counts as failing for program P when P(*x*) ≠ *m*(*x*). This gives a second spectrum that needs no ground truth. Errors and timeouts are outputs like any other, so a crash that most other solutions avoid also counts as a disagreement. The majority can be wrong, for example when most models share the same misunderstanding, so the agreement *a*(*x*) is kept and the ranker learns how much to trust each vote. The pseudo oracle flags 91.9% of the benchmark programs as wrong on at least one input.

Computing the vote for one problem takes O(|Q| × I) time with a hash map of output counts, where I is the number of inputs. It is computed once per problem from the stored outputs and shared by every program of that problem.

## 3.6 Cross sample consensus

The consensus of a line *s* in program P is the share of pool programs that contain exactly the same normalized line:

* *c*(*s*) = |{*q* in Q : *s* is a line of *q*}| / |Q|

Each pool program is stored as a hash set of its normalized lines, so *c*(*s*) takes O(|Q|) set lookups and a whole program of L lines takes O(L × |Q|). A line that most other solutions share is probably correct; a line that no other solution contains is where this program went its own way. Unlike the spectrum, consensus uses information from outside the program, which is why it can break the ties described in Section 3.4.

## 3.7 Static analysis

Pylint (errors and warnings only, with style and unused name messages disabled), mypy (with missing imports ignored) and Bandit run on each program, and each warning is mapped to its line. Starting three analyzers per program is slow, so programs are written to a temporary directory and each tool runs once on the whole batch. Results are cached under a SHA hash of the program text, so a program is never analyzed twice.

## 3.8 Line features

Every executable line becomes one row with 34 numeric features (Table 3). The ranker with tests uses the same features, with the spectrum computed from the real expected outputs instead of the pseudo oracle.

Caption: Table 3. The 34 features of the oracle free ranker

| Group | Count | Features |
|---|--:|---|
| Spectrum on the pseudo oracle | 6 | Ochiai, Tarantula, DStar, e_f ratio, e_p ratio, Ochiai rank within the program |
| Consensus | 1 | Share of other solutions containing the line |
| Program level | 2 | Number of executable lines, share of inputs that disagree with the majority |
| Position | 2 | Relative position in the function, is the last line |
| Static analysis | 3 | Pylint, mypy and Bandit warning counts |
| Syntax | 20 | Nesting depth, length, counts of comparisons, arithmetic, boolean operators, indexing, calls, numeric constants, comprehensions and lambdas, and statement type (return, if, for, while, assignment, augmented assignment, expression, try, with, other) |

## 3.9 Learning to rank

Bug localization is a ranking problem: a developer reads lines from the top, so only the order of lines within each program matters. CodeVerify therefore uses learning to rank instead of classifying each line on its own. Each program is one query group, each executable line is an item, and the label is 1 for bug lines and 0 otherwise.

The model is LightGBM [17] with the LambdaRank objective [18], also known as LambdaMART. It builds an ensemble of gradient boosted decision trees whose output is a score for each line. Training optimizes normalized discounted cumulative gain (NDCG) [25], which rewards placing the bug line near the top:

* DCG = Σ over positions *i* of (2^rel_i − 1) / log2(*i* + 1), and NDCG = DCG / (DCG of the ideal order)

NDCG is not differentiable, so LambdaRank uses a gradient for every pair of a bug line and a normal line in the same program. Each pair pushes the two scores apart, weighted by how much NDCG would change if the two lines swapped places. Each new tree is fitted to these pair gradients, so the model concentrates on mistakes near the top of the ranking, which are the ones a developer would notice.

The hyperparameters are 300 trees, learning rate 0.05, at most 15 leaves per tree, at least 20 lines per leaf, and 80% row and feature sampling per tree. They were fixed before the experiments and not tuned on the test folds. Training uses a fixed seed, a single thread and LightGBM's deterministic mode.

Evaluation uses 5 fold cross validation grouped by problem (scikit-learn GroupKFold), so all programs for a problem are in the same fold and the ranker is never tested on a problem it saw in training. Every program receives its score from the fold where it was held out. When two lines have equal scores, the order is decided randomly with the same fixed seed for every method, so no method gains from the order in which lines happen to be listed.

## 3.10 Labeling algorithm

To train and evaluate the ranker, every failing program needs its true bug lines. Asking people to label 4,669 programs was not possible, so CodeVerify labels them automatically with a minimal fix search that is verified by the tests (Algorithm 1).

Caption: Algorithm 1. Minimal test verified fix

```
input:  failing program B, passing programs for the same problem
B = normalize(B)
candidates = the 6 passing programs closest to B by line diff size
best = none
for each candidate P in candidates:
    H = non equal hunks of the line diff between B and P    (difflib)
    skip P if H has more than 8 hunks
    for k = 1 to 4:
        for each subset S of H with k hunks:
            skip S if it touches as many lines as best
            if all tests pass on apply(B, S):
                best = S
                stop trying larger k for this candidate
    stop early if best touches a single line
label = lines of B touched by best
localized if 1 to 5 lines, otherwise a rewrite
```

Replaced or deleted lines are labeled directly. For a pure insertion, where code is missing, the line before the insertion point is labeled, the usual convention for omission faults. With at most 8 hunks, a candidate has at most 8 + 28 + 56 + 70 = 162 subsets of up to 4 hunks, and the search stops after 30 test runs per program, so its cost is bounded. Test runs during the search stop at the first failing input, which makes most rejected subsets cheap. Of the 4,669 failing programs, 3,294 were localized, 1,374 needed a larger rewrite, and 1 did not parse.

## 3.11 LLM evidence prompt and cost cascade

Inspired by Sakura et al. [13], CodeVerify can pass its evidence to an LLM. The prompt contains the numbered code and, without any expected outputs: up to three inputs where the program disagrees with the majority of the other solutions (with the majority answer and how many solutions agree), the line by line variable values on one of those inputs from the value tracing mode, the lines that few or no other solutions contain, and the ranker's five most suspicious lines. The prompt tells the model that the majority can be wrong. The other LLM conditions use the code alone, the code with failing tests and expected outputs, or the code with every function and variable renamed.

CodeVerify is free to run, while LLM calls cost money and time. In the cascade, CodeVerify ranks every program and measures its own confidence as the score margin between its top two lines. Programs are sorted by margin, and only the least confident share is sent to the LLM; the rest keep CodeVerify's answer.

## 3.12 Online analysis of one program

Algorithm 2 is the code path used by the demo. The pool of stored outputs and the trained model are loaded once and kept in memory with a least recently used cache, so only the new program has to be executed.

Caption: Algorithm 2. Analyze one program in oracle free mode

```
input: problem p, code C
C = normalize(C)
T = run C on the inputs of p in the sandbox    (outputs + executed lines)
Q = stored outputs and normalized code of the other programs for p
for each input x:  m(x), a(x) = majority output of Q and its share
failing = inputs where C(x) differs from m(x)
if failing is empty:  report "agrees with the majority on every input"
for each executable line s of C:
    spectrum counts on failing / passing inputs, Ochiai, Tarantula, DStar
    consensus c(s), static warnings, syntax and position features
score every line with the trained ranker, sort by score
return ranked lines with their evidence, and the disagreeing inputs
```

## 3.13 Computation and running cost

All computation ran on ordinary CPUs; no GPU is needed. Table 4 gives the measured cost of each stage on a 2 core Intel Xeon at 2.1 GHz, running in a single process. The most expensive parts are executing and tracing the programs and the fix search, not the machine learning.

Caption: Table 4. Computation by stage

| Stage | Work | Measured cost | Total |
|---|---|---|---|
| Execute and trace | 6,131 programs × ≈207 inputs | median 0.04 s, mean 0.19 s per program | ≈ 20 min |
| Expected outputs | 164 reference solutions × inputs | run once, cached (239 MB) | minutes |
| Labeling | 4,669 failing programs | mean 0.35 s, max 4 s per program | ≈ 27 min |
| Static analysis | 6,131 programs, batched | 4.4 s per 100 programs | ≈ 5 min |
| Features and ranker | 5 folds, all ablations, one pool | 25 s per pool setting | < 2 min |
| LLM experiments | ≈ 4,400 localization calls + 820 generations | API calls on remote servers | hours, mostly waiting |
| Demo, one program | ≈ 207 traced runs + scoring | 1 to 20 s (first call loads the pool) | interactive |

The data are stored in simple formats so every stage can be rerun alone: generated programs and evaluation results as JSON Lines files per model, traces as gzip compressed pickles keyed by problem and sample, each holding a tuple (passed, output, executed lines, skipped) per input, features as compressed CSV tables, and trained models as LightGBM text files. Each stage caches its output, so changing the ranker does not require executing the programs again.

All experiments are deterministic for a given set of library versions. Running the same scripts with newer library versions (LightGBM 4.7, scikit-learn 1.9) changes the single line Top 1 of the oracle free ranker from 56.9% to 56.6%, one program out of 267.

## 3.14 Demo web application

The demo is a Flask application with a single page. The user picks one of the 164 HumanEval problems, pastes a solution, and chooses oracle free mode or the mode with tests. The server runs Algorithm 2 and shows, step by step, what was computed: how many inputs were run, how many other solutions voted and where the program disagrees with them, the code with the top three lines highlighted, and for each suspicious line its spectrum counts, its consensus, its static warnings and its rank under classic Ochiai for comparison. A short legend under each table explains every column. The demo runs entirely offline; no AI model is called unless an optional explanation feature is switched on with an API key.

## 3.15 Summary of computer science methods

Caption: Table 5. Computer science methods used in CodeVerify

| Area | Method | Where |
|---|---|---|
| Software testing | Spectrum based fault localization (Ochiai, Tarantula, DStar) | Section 3.4 |
| Software testing | Pseudo oracle by majority vote, related to N version programming and differential testing | Section 3.5 |
| Program analysis | AST parsing and normalization, executable statement extraction | Section 3.2 |
| Program analysis | Dynamic analysis by line tracing (sys.settrace) | Section 3.3 |
| Program analysis | Static analysis (Pylint, mypy, Bandit) | Section 3.7 |
| Systems and security | Process isolation, resource limits, timers, containers | Section 3.3 |
| Algorithms | Line diff (difflib), bounded subset search, hashing for set membership and caching | Sections 3.6, 3.7, 3.10 |
| Machine learning | Feature engineering, gradient boosted trees, learning to rank (LambdaRank, NDCG) | Sections 3.8, 3.9 |
| Machine learning | Grouped cross validation, ablation studies, leakage control | Sections 3.9, 5 |
| AI | LLM based fault localization, prompt design, selective prediction (cascade) | Section 3.11 |
| Statistics | McNemar and Wilcoxon paired tests | Section 5 |
| Web | Flask web application | Section 3.14 |

# 4. Dataset

## 4.1 Sources

The EvalPlus release contains the programs that seven models generated for HumanEval: GPT-4 and ChatGPT with greedy decoding, and StarCoder, CodeGen 16B, InCoder 6B, SantaCoder and Vicuna 13B with up to 200 samples per problem at temperature 0.2. I added a current model, Claude Haiku 5.5, with five samples per problem through the Anthropic API. The current Claude API does not accept a temperature setting, so these samples use the model's default sampling. For each model and problem, exact duplicates (programs with the same syntax tree) are removed, and for the EvalPlus models the eight most frequent unique programs are kept.

Every program runs against the HumanEval+ inputs: all base inputs plus a fixed random sample of 200 of the extra inputs per problem. As a check on the harness, the base pass rates for GPT-4 and ChatGPT match the published EvalPlus numbers exactly.

Caption: Table 6. Programs and pass rates by model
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
| **Total** | **6,131** | | | **4,831** |

How to read Table 6: *unique programs* counts distinct programs after removing exact duplicates; *pass base tests* is the share that passes the original HumanEval tests; *pass base + extra tests* is the share that also passes the HumanEval+ inputs used in this project, which catch more bugs, so it is always lower; *failing* is the number of unique programs that fail at least one input. Of the 4,831 failing programs, 4,669 could be run and labeled; the other 162 did not parse or crashed the test runner.

Pass rates for the sampled models are per unique program, so they are lower than the per sample pass rates usually reported. The failing column includes 162 programs that did not parse or crashed the test runner.

During data collection, 21 of Haiku's responses were cut off by the output token limit. These were a harness problem, not model bugs, so they were regenerated with a higher limit.

## 4.2 Bug line labeling

For each failing program, the passing programs for the same problem (from any model, plus the reference solution) are compared with it line by line, after normalizing all code with Python's own unparser so that comments and formatting do not count as differences. For the most similar passing programs, the search tries every subset of up to four of the differing regions, smallest first, and keeps the smallest set of edits that makes the buggy program pass every test. The buggy lines those edits touch are the labels. For missing code, the line just before the insertion point is labeled, the same convention FaultLoc uses [14]. Programs whose smallest fix touches more than five lines, or for which no nearby fix exists, are marked as rewrites: the model chose a wrong approach rather than making a local mistake, so line level localization is not meaningful for them.

Caption: Table 7. Labeling results
| Category | Programs |
|---|--:|
| Localized: fix touches 1 to 5 lines | 3,294 |
| of which single line | 1,787 |
| Rewrite: larger fix, or no nearby fix | 1,374 |
| Could not be normalized | 1 |
| **Total failing programs labeled** | **4,669** |

How to read Table 7: every failing program falls into exactly one category. *Localized* programs (3,294) have a verified fix of one to five lines and form the dataset; 1,787 of them need a single line change. *Rewrites* (1,374) needed a larger change and are left out, because pointing at one line would not help a developer there.

Among localized bugs, 90.4% of fixes replace existing lines rather than add missing code. Only 72 localized bugs come from the three strongest models (GPT-4, ChatGPT and Haiku), because these models fail rarely.

I checked a random sample of labels by hand. Most are clean one or two line fixes, such as a wrong comparison, a missing boolean check, or an off by one boundary.

# 5. Experimental Setup

## 5.1 Protocol

The ranker is evaluated with five fold cross validation grouped by problem, so it is never tested on a problem it trained on. Only programs with at least five executable lines are used (1,149 programs), because in shorter programs even a random order finds the bug almost immediately. The fairest single comparison is the subset of single line bugs (267 programs), where random order rarely gets lucky.

## 5.2 Metrics

* **Top N:** the share of programs where a true bug line is among the N highest ranked lines (N = 1, 3, 5).
* **EXAM:** the average share of the program's lines a developer would read before reaching the bug; lower is better.
* **Paired comparisons:** for two methods, the number of programs where each ranks the bug better, with a Wilcoxon signed rank test on the per program ranks.

## 5.3 Leakage checks

Labels come from passing programs, and the consensus and pseudo oracle signals use the same pool of programs, so the ranker could partly relearn how the labels were made. Three pool settings are compared: all other programs; leave fix out, which removes every program containing the fix that produced the label; and cross model, which uses only programs from other models. The strict leave fix out setting is used for the headline numbers.

## 5.4 LLM conditions

Claude Haiku 5.5 is shown the numbered code and asked for up to five line numbers, most likely first, in four conditions on the same programs: with three failing tests and their expected outputs; with the code only; with CodeVerify's evidence (Section 3.11, no expected outputs); and with the code only but every function, parameter and local variable renamed (for example `below_zero` becomes `f1` and `balance` becomes `v1`), keeping the same line numbers. The renamed condition tests how much the model relies on recognizing well known HumanEval code; the docstrings still describe the task, so the disguise is partial. Lines the model does not list are ranked after the listed ones in random order.

# 6. Results

## 6.1 RQ1 and RQ2: CodeVerify against classic fault localization

Table 8 shows the main comparison on single line bugs, the fairest subset, and Table 9 on all benchmark programs. All numbers use the strict leave fix out pool.

Caption: Table 8. Single line bugs in programs with 5+ executable lines (267 programs)
| System | Needs tests | Top 1 | Top 3 | Top 5 | EXAM |
|---|---|--:|--:|--:|--:|
| Random order | no | 21.0% | 47.9% | 76.0% | 54.3% |
| Ochiai | yes | 36.3% | 76.4% | 89.5% | 35.9% |
| Ochiai with pseudo oracle | no | 28.5% | 70.0% | 85.8% | 40.5% |
| CodeVerify ranker | yes | 56.2% | 79.4% | 91.8% | 31.1% |
| CodeVerify ranker | no | **56.9%** | 74.2% | 89.1% | 34.5% |

How to read Tables 8 and 9: each row is one way of ordering the lines of every program, and *needs tests* says whether it uses the benchmark's expected outputs. *Top 1*, *Top 3* and *Top 5* are the share of programs where a true bug line is among the first one, three or five lines; higher is better. *EXAM* is the average share of lines a developer reads before reaching the bug; lower is better. *Random order* shows what guessing achieves. *Ochiai with pseudo oracle* is plain Ochiai using the majority vote of Section 3.5 instead of expected outputs. *Consensus only* orders lines by the consensus signal alone, rarest first. The two *CodeVerify ranker* rows are the same model trained with spectra from real tests (yes) or from the pseudo oracle (no).

Caption: Table 9. All localized bugs in programs with 5+ executable lines (1,149 programs)
| System | Needs tests | Top 1 | Top 3 | Top 5 | EXAM |
|---|---|--:|--:|--:|--:|
| Random order | no | 52.7% | 82.3% | 93.6% | 32.5% |
| Ochiai | yes | 63.2% | 91.2% | 97.2% | 25.6% |
| DStar | yes | 67.4% | 92.3% | 97.4% | 24.5% |
| Ochiai with pseudo oracle | no | 61.1% | 89.8% | 96.3% | 26.8% |
| Consensus only | no | 78.2% | 87.8% | 95.2% | 24.6% |
| CodeVerify ranker | yes | 81.1% | 93.0% | 96.6% | 22.0% |
| CodeVerify ranker | no | 80.1% | 92.3% | 96.5% | 22.7% |

Without any tests or expected outputs, CodeVerify ranks the true bug line first in 56.9% of single line bugs, against 36.3% for Ochiai with the full test suite, a gain of about 20 points. Across all benchmark programs, it ranks the bug first in 80.1% of programs against 63.2% for Ochiai and 67.4% for DStar. The oracle free ranker is as accurate as the ranker that uses real tests, so for this task the pseudo oracle can replace expected outputs.

The pseudo oracle on its own is weaker than real tests (28.5% against 36.3% on single line bugs), because the majority of other solutions is sometimes wrong. It still flags the program as wrong on at least one input in 91.9% of failing programs, without any expected outputs, and the ranker learns how far to trust it. Random order looks strong in Table 9 because many labels cover several lines of a short program; this is why the single line subset is the main comparison.

Two further points come from these tables. First, CodeVerify's advantage is concentrated at the top of the ranking. On single line bugs without tests it puts the bug first far more often than Ochiai (56.9% against 36.3%), but its Top 3 and Top 5 are about the same as Ochiai with the full test suite (74.2% against 76.4%, and 89.1% against 89.5%), and its EXAM is only slightly better (34.5% against 35.9%). The ranker is trained to get the first position right, and Ochiai's ties, which hurt it at Top 1, matter less once three or five lines are read. With real tests the ranker is better at every cutoff (79.4% Top 3, 91.8% Top 5). Second, consensus alone is a strong signal: ordering lines by how rare they are among the other solutions already reaches 78.2% Top 1 on all programs, close to the full ranker, but its Top 3 (87.8%) is clearly lower. Consensus finds the bug line when it is unusual, and the other signals are needed when the buggy line looks like the lines other solutions wrote.

## 6.2 RQ3: Robustness and which signals matter

Caption: Table 10. Leakage checks: Top 1 under the three pool settings
| Pool setting | Oracle free, all | Oracle free, single line | With tests, all | With tests, single line |
|---|--:|--:|--:|--:|
| All other programs | 82.3% | 56.6% | 82.2% | 55.1% |
| Leave fix out | 80.1% | 56.9% | 81.1% | 56.2% |
| Cross model | 80.6% | 52.4% | 81.6% | 55.1% |

How to read Table 10: each row rebuilds the pool of other programs in a different way (Section 5.3) and retrains the rankers; each column is Top 1 for one ranker on all benchmark programs or on the single line subset. If the ranker were only relearning the labels, removing the fix from the pool (leave fix out) would make it collapse; instead Top 1 changes by at most about two points. The largest drop is the oracle free ranker on single line bugs in the cross model setting (52.4%): when programs from the same model are removed, the pool is smaller and less similar, so both the vote and consensus become noisier. The ranker with tests depends less on the pool and changes by at most about one point.

Removing every program that contains the labeling fix, or every program from the same model, lowers Top 1 by at most about four points. The ranker is not simply relearning how labels were made.

Caption: Table 11. Ablations: Top 1 on all benchmark programs (oracle free ranker, leave fix out)
| Configuration | Top 1 |
|---|--:|
| Full oracle free ranker | 80.1% |
| Without syntax features | 76.8% |
| Without consensus | 77.5% |
| Without pseudo oracle | 78.1% |
| Without static analysis | 80.9% |
| Static analysis and syntax only | 73.0% |
| With tests, SBFL features only | 64.1% |

How to read Table 11: each row retrains the oracle free ranker with one group of features removed (or with only some groups kept) and reports Top 1 on all 1,149 benchmark programs. A drop from 80.1% means the removed group was useful. *Static analysis and syntax only* uses no execution at all and still reaches 73.0%, because in short functions the type and position of a statement already narrow down where bugs usually are; the execution based signals add another seven points on top. *With tests, SBFL features only* uses only the classic spectrum scores and shows how far learning alone gets without the new signals.

Every signal designed for this project contributes. Removing consensus or the pseudo oracle costs two to three points each, and removing syntax costs about three. Static analysis adds nothing on this benchmark: most warnings in generated code concern style or unused names, not the functional bug. The largest jump comes from combining SBFL with the other signals: a ranker using only SBFL features reaches 64.1%, close to plain Ochiai, while the full ranker reaches about 80%. In the trained model, cross sample consensus carries a third of the total feature importance (33.4%), and the pseudo oracle features together carry about a quarter (at least 24.9%).

## 6.3 RQ4: CodeVerify against asking an LLM directly

Table 12 compares all systems on the same 1,091 programs, the benchmark programs for which every LLM condition was collected.

Caption: Table 12. All systems on the same 1,091 programs (Claude Haiku 5.5)
| System | Top 1 (all) | Top 3 (all) | Top 1 (single line, 254) | EXAM (all) |
|---|--:|--:|--:|--:|
| Ochiai (tests) | 62.1% | 91.1% | 37.8% | 26.1% |
| CodeVerify, no tests | 79.1% | 92.6% | 48.8% | 22.7% |
| CodeVerify, with tests | 79.7% | 92.4% | 48.0% | 22.5% |
| LLM, code only | 86.5% | 96.1% | 67.7% | 20.2% |
| LLM, code only, renamed code | 86.8% | 95.3% | 68.5% | 20.4% |
| LLM, with failing tests | 87.6% | 95.4% | 69.7% | 20.2% |
| LLM + CodeVerify evidence | **88.2%** | 94.8% | **71.7%** | 20.5% |
| CodeVerify + LLM answer as a feature | 86.4% | 95.2% | 66.9% | 20.3% |

How to read Table 12: all rows are measured on the same 1,091 programs, the benchmark programs for which every LLM condition was collected, so the numbers can be compared directly but differ slightly from Tables 8 and 9. *Top 1 (single line, 254)* is the single line subset of these programs. The LLM rows are the four prompt conditions of Section 5.4. *CodeVerify, with tests* (79.7%) is almost the same as without tests (79.1%), which repeats the main finding of Section 6.1 on this subset. *CodeVerify + LLM answer as a feature* adds the LLM's ranking to the ranker's features; it does not beat the LLM alone (86.4% against 86.5%). On EXAM, all LLM conditions are close (20.2% to 20.5%); the LLM's advantage is mostly in which line it puts first.

Asked directly, Claude Haiku 5.5 is more accurate than CodeVerify on this benchmark: 86.5% Top 1 from the code alone, against 79.1%. Per program, the LLM puts the bug first on 141 programs where CodeVerify does not, and CodeVerify on 60 where the LLM does not (McNemar test, p < 0.001). Test information barely helps the LLM: 87.6% with failing tests against 86.5% without (p = 0.16). The single line rates for CodeVerify in this table are lower than in Table 8 because this subset differs; all systems in Table 12 are compared on identical programs.

## 6.4 RQ5: Does CodeVerify's evidence help the LLM?

Given CodeVerify's evidence, with no expected outputs, Haiku reaches 88.2% Top 1, the highest of any system in the study. It ranks the bug first on 46 programs that it missed with the code alone, and loses 28 (McNemar test, p = 0.047). On single line bugs it rises from 67.7% to 71.7% (19 gained, 9 lost, p = 0.087). The evidence is at least as useful to the model as real failing tests with expected outputs (88.2% against 87.6%, p = 0.59), even though it needs no oracle. The gain is concentrated at the top position: Top 3 is slightly lower with evidence (94.8% against 96.1%), which suggests the evidence makes the model more decisive about its first choice.

The improvement is real but small, and it is at the edge of statistical significance. It agrees in direction with Sakura et al. [13], who found that line by line execution traces improve LLM fault localization on Java bugs.

Simply adding the LLM's answer to the ranker as a feature does not help (86.4%), so the useful direction is CodeVerify informing the LLM, not the reverse.

## 6.5 RQ6: Does the LLM rely on memorized solutions?

With every function, parameter and variable renamed, Haiku scores 86.8% against 86.5% on the original code (34 programs gained, 31 lost, p = 0.80). Disguising the code had no measurable effect, so there is no sign that the model's accuracy here comes from recognizing well known HumanEval solutions. This agrees with the memorization check in FaultLoc [14], which also found that reasoning over the code, not recall, drives LLM localization.

## 6.6 RQ7: Cost cascade

Caption: Table 13. Top 1 when CodeVerify's least confident programs are sent to the LLM
| Share of programs sent to the LLM | LLM code only | LLM + CodeVerify evidence |
|--:|--:|--:|
| 0% (CodeVerify alone) | 79.1% | 79.1% |
| 20% | 82.1% | 81.7% |
| 40% | 85.7% | 85.4% |
| 50% | 86.0% | 86.4% |
| 60% | **86.9%** | 87.6% |
| 80% | 86.8% | **88.3%** |
| 100% (LLM alone) | 86.5% | 88.2% |

How to read Table 13: each row sends a different share of programs to the LLM, always the ones where CodeVerify's top two scores are closest, and keeps CodeVerify's answer for the rest. The middle column uses the code only prompt and the right column the evidence prompt. The first row is CodeVerify alone and the last row is the LLM on every program.

Because CodeVerify knows when it is unsure, it can decide which programs need the LLM. Sending only the 60% of programs with the smallest score margin to the LLM gives 86.9%, slightly above calling the LLM on every program (86.5%). With the evidence prompt, sending 80% gives 88.3%, matching the best system while skipping a fifth of the calls. The two systems are also complementary: at least one of them ranks the bug first on 92.0% of programs, well above either alone, which leaves room for better ways of combining them.


# 7. Discussion

The results give a consistent picture. The signals that exist only because several solutions can be sampled, the pseudo oracle and cross sample consensus, are what make CodeVerify work. Together with simple syntax features, they lift line level localization about 20 points above classic spectrum based localization on single line bugs, and they do it without a single expected output. For a developer who has an AI assistant but no test oracle, which is the common case, this is the main practical result: other generated solutions are a free and effective source of evidence about where a program is wrong.

A current LLM reading the code is still more accurate on this benchmark, and it does not need tests either. Two common explanations for such a result do not hold here. The renamed code experiment shows the LLM is not relying on recognizing well known solutions, and the test conditions show its accuracy does not come from seeing expected outputs. The more likely reason is that HumanEval functions are short and self contained, with a docstring that states the intended behavior, which is the easiest possible setting for reading code. FaultLoc [14] shows the opposite end: in large real projects, even frontier agents recover only about a third of the true buggy lines. CodeVerify's signals come from execution, not from reading, and they do not depend on program size in the same way, which is a reason to expect its relative value to grow on larger code.

The most useful finding for practice is that the two approaches are complementary. CodeVerify's evidence gave the best accuracy in the study when passed to the LLM, the cascade matched or beat the LLM while calling it on fewer programs, and at least one of the two systems found the bug in 92% of programs. CodeVerify costs nothing per program, gives the same answer every time, and shows the evidence behind each ranked line; the LLM is more accurate on short code but costs money for each call. A practical tool would use CodeVerify first, explain its ranking, and call the LLM with CodeVerify's evidence only when it is unsure.

The gain from evidence is small, and an honest reading is that it is suggestive rather than conclusive: significant at the 0.05 level overall, not significant on the single line subset alone, and measured on one model. Testing it on larger programs, where reading alone is harder, is the most important next step.

## 7.1 Threats to validity

* **Benchmark.** HumanEval problems are short, single function, and public. Results may not carry over to larger programs, other languages, or code the models have never seen. FaultLoc [14] shows that localization in large real projects is much harder.
* **Bug sources.** Most labeled bugs come from smaller 2023 models. Bugs from strong models are few in this dataset, so conclusions about them are uncertain.
* **Labels.** Labels come from an automatic minimal fix search. A different but equally valid fix could touch other lines. The hand check found the labels sensible, and the leakage checks show the results are not an artifact of how labels were made, but some noise remains.
* **Test sample.** Programs run on all base inputs and 200 of the extra inputs per problem, so a few bugs that only the remaining inputs reveal are counted as passing.
* **One LLM.** The LLM experiments use one model. Stronger models would likely be more accurate, and results may change between model versions.
* **Renaming.** Renaming identifiers removes surface familiarity but leaves the docstring and structure, so it is only a partial test of memorization.

# 8. Conclusion and Future Work

This project built CodeVerify, a system that locates bugs in AI generated code by ranking lines with execution, consensus, static and syntax signals, and evaluated it on 3,294 automatically labeled bugs from eight language models. Without any tests, it ranks the true bug line first far more often than classic spectrum based fault localization does with full tests, and the signals designed for AI generated code, the pseudo oracle and cross sample consensus, are responsible for most of that gain. A current LLM asked directly is more accurate on this short, self contained benchmark, and its accuracy does not depend on test information or on recognizing well known code. CodeVerify's evidence made the LLM more accurate still, and a cascade that calls the LLM only when CodeVerify is unsure matched the LLM at lower cost. The dataset, labeling method, code and results are available in the project repository.

Future work includes testing on problems newer than the models' training data and on larger multi file programs, adding a signal from the generating model's own token probabilities, using stronger LLMs, and turning the cascade into a practical review tool.

# Acknowledgments

I thank my advisor, Dr. Bin Tang, and my committee members, Dr. Mohsen Beheshti and Dr. Benyamin Ahmadnia, for their guidance and feedback, and the EvalPlus authors for releasing the programs their study evaluated. I used an AI assistant (Claude) to help with parts of the implementation, data analysis and editing of this report. I designed the study, reviewed and tested all code, checked the results, and take responsibility for the work.

# References

[1] J. A. Jones and M. J. Harrold, "Empirical evaluation of the Tarantula automatic fault localization technique," in Proc. ASE, 2005.

[2] R. Abreu, P. Zoeteweij, and A. J. C. van Gemund, "On the accuracy of spectrum based fault localization," in Proc. TAICPART MUTATION, 2007.

[3] W. E. Wong, V. Debroy, R. Gao, and Y. Li, "The DStar method for effective software fault localization," IEEE Transactions on Reliability, vol. 63, no. 1, 2014.

[4] X. Li, W. Li, Y. Zhang, and L. Zhang, "DeepFL: Integrating multiple fault diagnosis dimensions for deep fault localization," in Proc. ISSTA, 2019.

[5] D. Zou, J. Liang, Y. Xiong, M. D. Ernst, and L. Zhang, "An empirical study of fault localization families and their combinations," IEEE Transactions on Software Engineering, vol. 47, no. 2, 2021.

[6] A. Z. H. Yang, C. Le Goues, R. Martins, and V. Hellendoorn, "Large language models for test free fault localization," in Proc. ICSE, 2024.

[7] S. Kang, G. An, and S. Yoo, "A quantitative and qualitative evaluation of LLM based explainable fault localization," in Proc. FSE, 2024.

[8] A. Stein, A. Wayne, A. Naik, M. Naik, and E. Wong, "Where's the bug? Attention probing for scalable fault localization," arXiv:2502.13966, 2025.

[9] F. Tambon, A. Moradi Dakhel, A. Nikanjam, F. Khomh, M. C. Desmarais, and G. Antoniol, "Bugs in large language models generated code: An empirical study," arXiv:2403.08937, 2024.

[10] R. Gao, A. Tahir, P. Liang, T. Susnjak, and F. Khomh, "A survey of bugs in AI generated code," arXiv:2512.05239, 2025.

[11] J. Liu, C. S. Xia, Y. Wang, and L. Zhang, "Is your code generated by ChatGPT really correct? Rigorous evaluation of large language models for code generation," in Proc. NeurIPS, 2023.

[12] L. Zhong, Z. Wang, and J. Shang, "Debug like a human: A large language model debugger via verifying runtime execution step by step," in Findings of ACL, 2024.

[13] T. Sakura, R. Soga, H. Kanuka, K. Shimari, and T. Ishio, "Fault localization using LLMs with line by line program execution traces," IEEE Access, vol. 14, 2026.

[14] J. Tu, S. Gaur, R. Murtinty, Z. Wang, T. Shi, D. Song, and C. Wang, "FaultLoc: Evaluating coding agents for fault localization," AIWILD Workshop at ICML, 2026.

[15] M. Chen et al., "Evaluating large language models trained on code," arXiv:2107.03374, 2021.

[16] R. Just, D. Jalali, and M. D. Ernst, "Defects4J: A database of existing faults to enable controlled testing studies for Java programs," in Proc. ISSTA, 2014.

[17] G. Ke et al., "LightGBM: A highly efficient gradient boosting decision tree," in Proc. NeurIPS, 2017.

[18] C. J. C. Burges, "From RankNet to LambdaRank to LambdaMART: An overview," Microsoft Research Technical Report MSR-TR-2010-82, 2010.

[19] W. E. Wong, R. Gao, Y. Li, R. Abreu, and F. Wotawa, "A survey on software fault localization," IEEE Transactions on Software Engineering, vol. 42, no. 8, 2016.

[20] Z. Wang, Z. Zhou, D. Song, Y. Huang, S. Chen, L. Ma, and T. Zhang, "Towards understanding the characteristics of code generation errors made by large language models," arXiv:2406.08731, 2024.

[21] B. Chen, F. Zhang, A. Nguyen, D. Zan, Z. Lin, J.-G. Lou, and W. Chen, "CodeT: Code generation with generated tests," in Proc. ICLR, 2023.

[22] A. Avizienis, "The N version approach to fault tolerant software," IEEE Transactions on Software Engineering, vol. SE-11, no. 12, 1985.

[23] J. C. Knight and N. G. Leveson, "An experimental evaluation of the assumption of independence in multiversion programming," IEEE Transactions on Software Engineering, vol. SE-12, no. 1, 1986.

[24] E. T. Barr, M. Harman, P. McMinn, M. Shahbaz, and S. Yoo, "The oracle problem in software testing: A survey," IEEE Transactions on Software Engineering, vol. 41, no. 5, 2015.

[25] K. Järvelin and J. Kekäläinen, "Cumulated gain based evaluation of IR techniques," ACM Transactions on Information Systems, vol. 20, no. 4, 2002.

[26] W. M. McKeeman, "Differential testing for software," Digital Technical Journal, vol. 10, no. 1, 1998.

# Appendix A. Reproducing the Results

All code, data, labels, features, trained models and results are in the project repository. Code that executes generated programs needs Linux, WSL or Docker; the scripts that only call the API also run on Windows.

* `python scripts/evaluate.py` runs every generated program against the tests.
* `python scripts/label.py` labels bug lines.
* `python scripts/experiment.py --pool leave_fix_out --rebuild-features` builds features and runs the ranker experiments (also with `--pool all` and `--pool cross_model`).
* `python scripts/build_evidence.py` builds the LLM evidence and renamed code.
* `python scripts/llm_baseline.py run --model anthropic:claude-haiku-5-5 --variant code_only` (also `tests`, `evidence`, `renamed`) collects LLM answers.
* `python scripts/compare_llm.py --model anthropic:claude-haiku-5-5` produces the LLM comparison and cascade.
* `python app/server.py` starts the demo.
