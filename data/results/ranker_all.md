Pool setting: all. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1113 | 50.8% | 81.7% | 92.3% | 2.34 | 33.1% |
| Ochiai (tests) | 1113 | 64.4% | 91.1% | 96.9% | 1.68 | 25.2% |
| DStar (tests) | 1113 | 68.8% | 91.6% | 97.0% | 1.61 | 24.3% |
| Ochiai (pseudo oracle) | 1113 | 60.4% | 87.9% | 96.0% | 1.89 | 27.7% |
| Consensus only | 1113 | 81.1% | 88.7% | 95.2% | 1.72 | 23.6% |
| CodeVerify (tests) | 1113 | 82.2% | 93.1% | 98.1% | 1.44 | 21.3% |
| CodeVerify (oracle free) | 1113 | 84.0% | 93.4% | 97.6% | 1.41 | 21.4% |
| oracle free, no pseudo | 1113 | 81.6% | 93.6% | 97.8% | 1.45 | 21.7% |
| oracle free, no consensus | 1113 | 78.9% | 92.3% | 97.2% | 1.55 | 22.7% |
| oracle free, no static | 1113 | 83.8% | 93.7% | 97.8% | 1.39 | 21.2% |
| oracle free, no syntax | 1113 | 79.5% | 90.9% | 96.4% | 1.6 | 22.9% |
| oracle free, static + syntax only | 1113 | 73.9% | 90.5% | 96.3% | 1.67 | 24.5% |
| tests, no sbfl | 1113 | 81.6% | 93.6% | 97.8% | 1.45 | 21.7% |
| tests, no consensus | 1113 | 76.2% | 92.5% | 97.5% | 1.58 | 23.0% |
| tests, no static | 1113 | 81.7% | 94.1% | 97.6% | 1.42 | 21.3% |
| tests, no syntax | 1113 | 77.7% | 91.9% | 97.8% | 1.64 | 23.1% |
| tests, SBFL features only | 1113 | 62.2% | 90.8% | 97.4% | 1.79 | 26.3% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 248 | 13.7% | 44.4% | 71.8% | 4.48 | 57.5% |
| Ochiai (tests) | 248 | 41.1% | 75.8% | 87.1% | 2.53 | 35.3% |
| CodeVerify (tests) | 248 | 56.5% | 75.4% | 91.9% | 2.35 | 30.4% |
| Ochiai (pseudo oracle) | 248 | 27.4% | 61.3% | 83.1% | 3.35 | 44.4% |
| CodeVerify (oracle free) | 248 | 58.9% | 77.0% | 91.1% | 2.29 | 31.8% |

Pseudo oracle flags the program as wrong on at least one input: 90.6% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 37.5%
* syn_len: 8.6%
* line_pos: 6.6%
* prog_n_exec: 5.6%
* pseudo_dstar: 4.6%
* pseudo_tarantula: 4.6%
* pseudo_rank: 4.0%
* syn_call: 4.0%
* pseudo_ochiai: 4.0%
* prog_pseudo_fail_frac: 4.0%

Top features, ranker with tests:

* cons_line_frac: 38.7%
* syn_len: 10.3%
* sbfl_ochiai: 6.2%
* sbfl_rank: 6.0%
* line_pos: 5.7%
* sbfl_dstar: 5.2%
* prog_n_exec: 4.6%
* syn_call: 3.8%
* sbfl_tarantula: 3.8%
* sbfl_ef_ratio: 2.9%
