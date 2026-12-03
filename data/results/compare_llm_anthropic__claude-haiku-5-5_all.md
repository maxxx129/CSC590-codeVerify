LLM comparison, anthropic:claude-haiku-5-5, pool setting all.

all:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 1091 | 50.0% | 80.8% | 91.9% | 34.3% |
| Ochiai (tests) | 1091 | 62.1% | 91.1% | 96.9% | 26.1% |
| CodeVerify oracle free | 1091 | 80.8% | 92.6% | 98.2% | 22.1% |
| CodeVerify with tests | 1091 | 81.8% | 92.8% | 97.8% | 22.1% |
| LLM with failing tests (claude-haiku-5-5) | 1091 | 87.6% | 95.4% | 98.0% | 20.2% |
| LLM code only (claude-haiku-5-5) | 1091 | 86.5% | 96.1% | 98.0% | 20.2% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 1091 | 88.2% | 94.8% | 98.1% | 20.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 1091 | 86.8% | 95.3% | 97.9% | 20.4% |
| CodeVerify oracle free + LLM code only answer as feature | 1091 | 86.4% | 94.9% | 98.4% | 20.4% |

single line bugs:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 254 | 14.6% | 44.1% | 71.7% | 59.3% |
| Ochiai (tests) | 254 | 37.8% | 75.6% | 87.8% | 36.7% |
| CodeVerify oracle free | 254 | 52.0% | 76.8% | 93.7% | 33.1% |
| CodeVerify with tests | 254 | 51.6% | 77.6% | 93.3% | 33.5% |
| LLM with failing tests (claude-haiku-5-5) | 254 | 69.7% | 84.3% | 92.9% | 27.2% |
| LLM code only (claude-haiku-5-5) | 254 | 67.7% | 88.2% | 93.7% | 26.3% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 254 | 71.7% | 82.3% | 93.3% | 28.1% |
| LLM code only, renamed code (claude-haiku-5-5) | 254 | 68.5% | 83.9% | 92.9% | 27.5% |
| CodeVerify oracle free + LLM code only answer as feature | 254 | 64.2% | 83.5% | 93.7% | 28.4% |

bugs from strong models:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 25 | 44.0% | 88.0% | 92.0% | 30.5% |
| Ochiai (tests) | 25 | 68.0% | 92.0% | 96.0% | 23.7% |
| CodeVerify oracle free | 25 | 76.0% | 84.0% | 92.0% | 25.9% |
| CodeVerify with tests | 25 | 80.0% | 84.0% | 92.0% | 25.3% |
| LLM with failing tests (claude-haiku-5-5) | 25 | 80.0% | 96.0% | 96.0% | 22.0% |
| LLM code only (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 21.4% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 25 | 80.0% | 92.0% | 96.0% | 22.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 22.6% |
| CodeVerify oracle free + LLM code only answer as feature | 25 | 80.0% | 88.0% | 96.0% | 22.4% |

Paired comparisons (Wilcoxon signed rank test on per program ranks):

* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free: first better on 162, same on 852, second better on 77 (p = 8.7e-06)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 986, second better on 50 (p = 0.82)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free: first better on 166, same on 836, second better on 89 (p = 2.5e-05)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free: first better on 153, same on 871, second better on 67 (p = 2.3e-05)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 67, same on 958, second better on 66 (p = 0.56)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free: first better on 163, same on 842, second better on 86 (p = 0.00026)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 983, second better on 53 (p = 0.61)

Top 1 McNemar tests (programs where only one system ranks the bug first):

* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 36, only second 24 (p = 0.16)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 15, only second 10 (p = 0.42)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 46, only second 28 (p = 0.047)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 19, only second 9 (p = 0.087)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 34, only second 31 (p = 0.8)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 13, only second 11 (p = 0.84)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 130, only second 56 (p = 5.9e-08)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 58, only second 13 (p = 6.3e-08)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 126, only second 64 (p = 8.1e-06)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 56, only second 16 (p = 2.4e-06)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 124, only second 44 (p = 5.2e-10)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 56, only second 6 (p = 3e-11)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 125, only second 60 (p = 2e-06)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 57, only second 15 (p = 6.5e-07)

Cascade with LLM code only (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 80.8% | 92.6% |
| 10% | 81.7% | 92.4% |
| 20% | 82.6% | 92.6% |
| 30% | 83.4% | 93.6% |
| 40% | 83.9% | 94.0% |
| 50% | 85.3% | 94.1% |
| 60% | 86.6% | 94.9% |
| 70% | 86.6% | 95.1% |
| 80% | 86.5% | 95.5% |
| 90% | 86.8% | 95.8% |
| 100% | 86.5% | 96.1% |

Either system right: 92.4%

Cascade with LLM + CodeVerify evidence (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 80.8% | 92.6% |
| 10% | 81.9% | 92.4% |
| 20% | 82.6% | 92.6% |
| 30% | 83.6% | 93.2% |
| 40% | 84.4% | 93.7% |
| 50% | 85.8% | 93.9% |
| 60% | 86.7% | 93.9% |
| 70% | 87.4% | 94.1% |
| 80% | 87.5% | 94.5% |
| 90% | 88.3% | 94.6% |
| 100% | 88.2% | 94.8% |

Either system right: 92.2%
