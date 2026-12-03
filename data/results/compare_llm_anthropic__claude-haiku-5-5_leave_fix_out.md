LLM comparison, anthropic:claude-haiku-5-5, pool setting leave_fix_out.

all:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 1091 | 50.0% | 80.8% | 91.9% | 34.3% |
| Ochiai (tests) | 1091 | 62.1% | 91.1% | 96.9% | 26.1% |
| CodeVerify oracle free | 1091 | 79.1% | 92.6% | 97.8% | 22.7% |
| CodeVerify with tests | 1091 | 79.7% | 92.4% | 97.7% | 22.5% |
| LLM with failing tests (claude-haiku-5-5) | 1091 | 87.6% | 95.4% | 98.0% | 20.2% |
| LLM code only (claude-haiku-5-5) | 1091 | 86.5% | 96.1% | 98.0% | 20.2% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 1091 | 88.2% | 94.8% | 98.1% | 20.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 1091 | 86.8% | 95.3% | 97.9% | 20.4% |
| CodeVerify oracle free + LLM code only answer as feature | 1091 | 86.4% | 95.2% | 98.4% | 20.3% |

single line bugs:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 254 | 14.6% | 44.1% | 71.7% | 59.3% |
| Ochiai (tests) | 254 | 37.8% | 75.6% | 87.8% | 36.7% |
| CodeVerify oracle free | 254 | 48.8% | 73.6% | 91.7% | 35.3% |
| CodeVerify with tests | 254 | 48.0% | 74.0% | 93.7% | 34.6% |
| LLM with failing tests (claude-haiku-5-5) | 254 | 69.7% | 84.3% | 92.9% | 27.2% |
| LLM code only (claude-haiku-5-5) | 254 | 67.7% | 88.2% | 93.7% | 26.3% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 254 | 71.7% | 82.3% | 93.3% | 28.1% |
| LLM code only, renamed code (claude-haiku-5-5) | 254 | 68.5% | 83.9% | 92.9% | 27.5% |
| CodeVerify oracle free + LLM code only answer as feature | 254 | 66.9% | 84.3% | 94.5% | 27.9% |

bugs from strong models:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 25 | 44.0% | 88.0% | 92.0% | 30.5% |
| Ochiai (tests) | 25 | 68.0% | 92.0% | 96.0% | 23.7% |
| CodeVerify oracle free | 25 | 76.0% | 80.0% | 96.0% | 26.7% |
| CodeVerify with tests | 25 | 80.0% | 88.0% | 92.0% | 24.6% |
| LLM with failing tests (claude-haiku-5-5) | 25 | 80.0% | 96.0% | 96.0% | 22.0% |
| LLM code only (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 21.4% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 25 | 80.0% | 92.0% | 96.0% | 22.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 22.6% |
| CodeVerify oracle free + LLM code only answer as feature | 25 | 76.0% | 88.0% | 96.0% | 23.3% |

Paired comparisons (Wilcoxon signed rank test on per program ranks):

* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free: first better on 177, same on 835, second better on 79 (p = 5.7e-08)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 986, second better on 50 (p = 0.82)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free: first better on 180, same on 829, second better on 82 (p = 4.4e-08)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free: first better on 174, same on 851, second better on 66 (p = 4.4e-09)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 67, same on 958, second better on 66 (p = 0.56)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free: first better on 184, same on 825, second better on 82 (p = 1.6e-07)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 983, second better on 53 (p = 0.61)

Top 1 McNemar tests (programs where only one system ranks the bug first):

* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 36, only second 24 (p = 0.16)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 15, only second 10 (p = 0.42)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 46, only second 28 (p = 0.047)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 19, only second 9 (p = 0.087)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 34, only second 31 (p = 0.8)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 13, only second 11 (p = 0.84)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 145, only second 52 (p = 2.4e-11)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 64, only second 11 (p = 3.1e-10)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 141, only second 60 (p = 1.1e-08)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 62, only second 14 (p = 2.3e-08)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 140, only second 41 (p = 7.4e-14)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 63, only second 5 (p = 7.7e-14)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 141, only second 57 (p = 2.1e-09)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 63, only second 13 (p = 5e-09)

Cascade with LLM code only (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 79.1% | 92.6% |
| 10% | 81.5% | 93.6% |
| 20% | 82.1% | 94.0% |
| 30% | 83.7% | 94.2% |
| 40% | 85.7% | 95.0% |
| 50% | 86.0% | 95.2% |
| 60% | 86.9% | 95.7% |
| 70% | 86.2% | 95.5% |
| 80% | 86.8% | 95.6% |
| 90% | 86.6% | 95.9% |
| 100% | 86.5% | 96.1% |

Either system right: 92.0%

Cascade with LLM + CodeVerify evidence (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 79.1% | 92.6% |
| 10% | 81.0% | 93.4% |
| 20% | 81.7% | 93.7% |
| 30% | 83.2% | 93.9% |
| 40% | 85.4% | 93.9% |
| 50% | 86.4% | 94.1% |
| 60% | 87.6% | 94.5% |
| 70% | 87.5% | 94.4% |
| 80% | 88.3% | 94.4% |
| 90% | 88.3% | 94.7% |
| 100% | 88.2% | 94.8% |

Either system right: 91.9%
