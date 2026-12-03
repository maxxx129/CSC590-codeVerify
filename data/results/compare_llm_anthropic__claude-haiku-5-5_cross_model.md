LLM comparison, anthropic:claude-haiku-5-5, pool setting cross_model.

all:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 1091 | 50.0% | 80.8% | 91.9% | 34.3% |
| Ochiai (tests) | 1091 | 62.1% | 91.1% | 96.9% | 26.1% |
| CodeVerify oracle free | 1091 | 79.6% | 92.2% | 97.6% | 22.6% |
| CodeVerify with tests | 1091 | 82.6% | 93.2% | 98.0% | 21.8% |
| LLM with failing tests (claude-haiku-5-5) | 1091 | 87.6% | 95.4% | 98.0% | 20.2% |
| LLM code only (claude-haiku-5-5) | 1091 | 86.5% | 96.1% | 98.0% | 20.2% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 1091 | 88.2% | 94.8% | 98.1% | 20.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 1091 | 86.8% | 95.3% | 97.9% | 20.4% |
| CodeVerify oracle free + LLM code only answer as feature | 1091 | 86.4% | 95.1% | 98.3% | 20.3% |

single line bugs:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 254 | 14.6% | 44.1% | 71.7% | 59.3% |
| Ochiai (tests) | 254 | 37.8% | 75.6% | 87.8% | 36.7% |
| CodeVerify oracle free | 254 | 47.6% | 74.8% | 91.3% | 34.6% |
| CodeVerify with tests | 254 | 53.9% | 77.2% | 92.1% | 33.5% |
| LLM with failing tests (claude-haiku-5-5) | 254 | 69.7% | 84.3% | 92.9% | 27.2% |
| LLM code only (claude-haiku-5-5) | 254 | 67.7% | 88.2% | 93.7% | 26.3% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 254 | 71.7% | 82.3% | 93.3% | 28.1% |
| LLM code only, renamed code (claude-haiku-5-5) | 254 | 68.5% | 83.9% | 92.9% | 27.5% |
| CodeVerify oracle free + LLM code only answer as feature | 254 | 65.4% | 84.6% | 92.9% | 27.9% |

bugs from strong models:

| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |
|---|--:|--:|--:|--:|--:|
| Random order | 25 | 44.0% | 88.0% | 92.0% | 30.5% |
| Ochiai (tests) | 25 | 68.0% | 92.0% | 96.0% | 23.7% |
| CodeVerify oracle free | 25 | 80.0% | 88.0% | 92.0% | 23.2% |
| CodeVerify with tests | 25 | 76.0% | 80.0% | 92.0% | 26.6% |
| LLM with failing tests (claude-haiku-5-5) | 25 | 80.0% | 96.0% | 96.0% | 22.0% |
| LLM code only (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 21.4% |
| LLM + CodeVerify evidence (claude-haiku-5-5) | 25 | 80.0% | 92.0% | 96.0% | 22.5% |
| LLM code only, renamed code (claude-haiku-5-5) | 25 | 76.0% | 96.0% | 96.0% | 22.6% |
| CodeVerify oracle free + LLM code only answer as feature | 25 | 76.0% | 88.0% | 100.0% | 22.5% |

Paired comparisons (Wilcoxon signed rank test on per program ranks):

* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free: first better on 160, same on 861, second better on 70 (p = 5.5e-08)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 986, second better on 50 (p = 0.82)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free: first better on 164, same on 850, second better on 77 (p = 1.2e-07)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free: first better on 167, same on 858, second better on 66 (p = 1.8e-08)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 67, same on 958, second better on 66 (p = 0.56)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free: first better on 168, same on 842, second better on 81 (p = 6.7e-07)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5): first better on 55, same on 983, second better on 53 (p = 0.61)

Top 1 McNemar tests (programs where only one system ranks the bug first):

* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 36, only second 24 (p = 0.16)
* LLM with failing tests (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 15, only second 10 (p = 0.42)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 46, only second 28 (p = 0.047)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 19, only second 9 (p = 0.087)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), all: only first 34, only second 31 (p = 0.8)
* LLM code only, renamed code (claude-haiku-5-5) vs LLM code only (claude-haiku-5-5), single line bugs: only first 13, only second 11 (p = 0.84)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 128, only second 40 (p = 6.2e-12)
* LLM with failing tests (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 64, only second 8 (p = 5.8e-12)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 124, only second 48 (p = 6.1e-09)
* LLM code only (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 62, only second 11 (p = 9.1e-10)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 130, only second 36 (p = 1.1e-13)
* LLM + CodeVerify evidence (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 66, only second 5 (p = 1.2e-14)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, all: only first 126, only second 47 (p = 1.6e-09)
* LLM code only, renamed code (claude-haiku-5-5) vs CodeVerify oracle free, single line bugs: only first 64, only second 11 (p = 3.1e-10)

Cascade with LLM code only (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 79.6% | 92.2% |
| 10% | 81.2% | 92.6% |
| 20% | 82.3% | 93.4% |
| 30% | 83.3% | 93.1% |
| 40% | 84.2% | 94.0% |
| 50% | 84.8% | 94.4% |
| 60% | 85.5% | 94.7% |
| 70% | 86.0% | 95.1% |
| 80% | 86.6% | 95.7% |
| 90% | 86.7% | 96.0% |
| 100% | 86.5% | 96.1% |

Either system right: 90.9%

Cascade with LLM + CodeVerify evidence (claude-haiku-5-5): Top 1 when the least confident share of programs goes to the LLM

| Share sent to LLM | Top 1 | Top 3 |
|--:|--:|--:|
| 0% | 79.6% | 92.2% |
| 10% | 81.2% | 92.3% |
| 20% | 82.3% | 92.9% |
| 30% | 83.7% | 92.7% |
| 40% | 84.5% | 93.1% |
| 50% | 85.5% | 93.5% |
| 60% | 86.3% | 93.9% |
| 70% | 87.1% | 94.0% |
| 80% | 88.0% | 94.5% |
| 90% | 88.3% | 94.8% |
| 100% | 88.2% | 94.8% |

Either system right: 91.5%
