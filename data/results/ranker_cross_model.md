Pool setting: cross_model. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1113 | 50.8% | 81.7% | 92.3% | 2.34 | 33.1% |
| Ochiai (tests) | 1113 | 64.4% | 91.1% | 96.9% | 1.68 | 25.2% |
| DStar (tests) | 1113 | 68.8% | 91.6% | 97.0% | 1.61 | 24.3% |
| Ochiai (pseudo oracle) | 1113 | 60.7% | 88.3% | 96.2% | 1.82 | 27.1% |
| Consensus only | 1113 | 75.9% | 88.1% | 95.4% | 1.78 | 24.5% |
| CodeVerify (tests) | 1113 | 82.0% | 92.5% | 97.6% | 1.49 | 22.0% |
| CodeVerify (oracle free) | 1113 | 80.6% | 92.5% | 97.2% | 1.5 | 22.5% |
| oracle free, no pseudo | 1113 | 79.2% | 91.8% | 96.4% | 1.53 | 22.9% |
| oracle free, no consensus | 1113 | 77.8% | 92.8% | 97.4% | 1.55 | 22.6% |
| oracle free, no static | 1113 | 81.4% | 92.2% | 96.8% | 1.5 | 22.4% |
| oracle free, no syntax | 1113 | 76.1% | 89.8% | 96.3% | 1.7 | 24.1% |
| oracle free, static + syntax only | 1113 | 73.9% | 90.5% | 96.3% | 1.67 | 24.5% |
| tests, no sbfl | 1113 | 79.2% | 91.8% | 96.4% | 1.53 | 22.9% |
| tests, no consensus | 1113 | 76.2% | 92.5% | 97.5% | 1.58 | 23.0% |
| tests, no static | 1113 | 80.2% | 93.4% | 97.3% | 1.48 | 22.1% |
| tests, no syntax | 1113 | 77.9% | 92.3% | 97.3% | 1.6 | 23.0% |
| tests, SBFL features only | 1113 | 62.2% | 90.8% | 97.4% | 1.79 | 26.3% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 248 | 13.7% | 44.4% | 71.8% | 4.48 | 57.5% |
| Ochiai (tests) | 248 | 41.1% | 75.8% | 87.1% | 2.53 | 35.3% |
| CodeVerify (tests) | 248 | 55.6% | 75.8% | 91.9% | 2.48 | 32.8% |
| Ochiai (pseudo oracle) | 248 | 28.6% | 62.9% | 84.3% | 3.06 | 42.3% |
| CodeVerify (oracle free) | 248 | 52.4% | 73.4% | 88.7% | 2.54 | 35.0% |

Pseudo oracle flags the program as wrong on at least one input: 92.7% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 30.5%
* syn_len: 10.0%
* line_pos: 7.4%
* pseudo_dstar: 5.9%
* prog_n_exec: 5.7%
* prog_pseudo_fail_frac: 5.4%
* syn_binop: 5.2%
* pseudo_ochiai: 4.3%
* pseudo_rank: 4.3%
* pseudo_tarantula: 3.9%

Top features, ranker with tests:

* cons_line_frac: 31.4%
* syn_len: 11.3%
* sbfl_rank: 7.2%
* line_pos: 6.7%
* sbfl_dstar: 6.3%
* prog_n_exec: 5.8%
* sbfl_ochiai: 5.8%
* sbfl_tarantula: 4.7%
* syn_binop: 4.1%
* sbfl_ef_ratio: 2.9%
