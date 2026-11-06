Pool setting: leave_fix_out. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1113 | 50.8% | 81.7% | 92.3% | 2.34 | 33.1% |
| Ochiai (tests) | 1113 | 64.4% | 91.1% | 96.9% | 1.68 | 25.2% |
| DStar (tests) | 1113 | 68.8% | 91.6% | 97.0% | 1.61 | 24.3% |
| Ochiai (pseudo oracle) | 1113 | 61.5% | 87.7% | 96.0% | 1.88 | 27.5% |
| Consensus only | 1113 | 78.3% | 87.8% | 95.0% | 1.78 | 24.5% |
| CodeVerify (tests) | 1113 | 79.1% | 92.8% | 97.8% | 1.51 | 22.4% |
| CodeVerify (oracle free) | 1113 | 80.3% | 92.9% | 97.6% | 1.48 | 22.3% |
| oracle free, no pseudo | 1113 | 76.8% | 90.7% | 96.9% | 1.59 | 23.6% |
| oracle free, no consensus | 1113 | 77.9% | 92.6% | 97.6% | 1.53 | 22.6% |
| oracle free, no static | 1113 | 80.6% | 92.9% | 97.4% | 1.47 | 22.3% |
| oracle free, no syntax | 1113 | 75.5% | 91.8% | 96.9% | 1.62 | 23.6% |
| oracle free, static + syntax only | 1113 | 73.9% | 90.5% | 96.3% | 1.67 | 24.5% |
| tests, no sbfl | 1113 | 76.8% | 90.7% | 96.9% | 1.59 | 23.6% |
| tests, no consensus | 1113 | 76.2% | 92.5% | 97.5% | 1.58 | 23.0% |
| tests, no static | 1113 | 78.7% | 93.1% | 97.9% | 1.49 | 22.2% |
| tests, no syntax | 1113 | 75.7% | 91.2% | 96.8% | 1.65 | 23.5% |
| tests, SBFL features only | 1113 | 62.2% | 90.8% | 97.4% | 1.79 | 26.3% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 248 | 13.7% | 44.4% | 71.8% | 4.48 | 57.5% |
| Ochiai (tests) | 248 | 41.1% | 75.8% | 87.1% | 2.53 | 35.3% |
| CodeVerify (tests) | 248 | 56.0% | 76.2% | 91.9% | 2.48 | 32.4% |
| Ochiai (pseudo oracle) | 248 | 28.2% | 60.1% | 83.1% | 3.37 | 44.7% |
| CodeVerify (oracle free) | 248 | 53.6% | 75.4% | 91.1% | 2.42 | 33.5% |

Pseudo oracle flags the program as wrong on at least one input: 89.0% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 30.3%
* syn_len: 12.2%
* line_pos: 7.4%
* prog_n_exec: 6.1%
* pseudo_rank: 5.0%
* prog_pseudo_fail_frac: 4.7%
* pseudo_ochiai: 4.4%
* pseudo_tarantula: 4.3%
* syn_binop: 3.7%
* pseudo_dstar: 3.6%

Top features, ranker with tests:

* cons_line_frac: 31.2%
* syn_len: 12.8%
* sbfl_rank: 7.8%
* sbfl_ochiai: 6.9%
* line_pos: 6.1%
* sbfl_dstar: 5.2%
* sbfl_tarantula: 4.7%
* prog_n_exec: 4.6%
* syn_call: 3.0%
* syn_depth: 2.9%
