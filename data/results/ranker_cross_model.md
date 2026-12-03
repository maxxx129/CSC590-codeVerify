Pool setting: cross_model. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1149 | 52.7% | 82.3% | 93.6% | 2.27 | 32.5% |
| Ochiai (tests) | 1149 | 63.2% | 91.2% | 97.2% | 1.7 | 25.6% |
| DStar (tests) | 1149 | 67.4% | 92.3% | 97.4% | 1.62 | 24.5% |
| Ochiai (pseudo oracle) | 1149 | 60.6% | 89.6% | 96.0% | 1.82 | 26.8% |
| Consensus only | 1149 | 76.8% | 88.9% | 95.8% | 1.71 | 24.1% |
| CodeVerify (tests) | 1149 | 81.6% | 93.5% | 97.6% | 1.45 | 21.9% |
| CodeVerify (oracle free) | 1149 | 80.6% | 91.8% | 97.0% | 1.49 | 22.5% |
| oracle free, no pseudo | 1149 | 79.4% | 92.4% | 97.1% | 1.52 | 22.7% |
| oracle free, no consensus | 1149 | 76.9% | 92.3% | 98.2% | 1.53 | 22.7% |
| oracle free, no static | 1149 | 80.9% | 91.6% | 97.3% | 1.5 | 22.5% |
| oracle free, no syntax | 1149 | 77.1% | 91.6% | 96.7% | 1.65 | 23.4% |
| oracle free, static + syntax only | 1149 | 73.0% | 90.6% | 96.7% | 1.62 | 24.1% |
| tests, no sbfl | 1149 | 79.4% | 92.4% | 97.1% | 1.52 | 22.7% |
| tests, no consensus | 1149 | 78.5% | 93.1% | 98.3% | 1.5 | 22.0% |
| tests, no static | 1149 | 81.7% | 92.3% | 97.4% | 1.48 | 22.3% |
| tests, no syntax | 1149 | 78.9% | 92.4% | 95.8% | 1.62 | 22.7% |
| tests, SBFL features only | 1149 | 64.1% | 90.9% | 97.4% | 1.77 | 25.6% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 267 | 21.0% | 47.9% | 76.0% | 4.21 | 54.3% |
| Ochiai (tests) | 267 | 36.3% | 76.4% | 89.5% | 2.54 | 35.9% |
| CodeVerify (tests) | 267 | 55.1% | 78.3% | 92.5% | 2.3 | 32.5% |
| Ochiai (pseudo oracle) | 267 | 27.7% | 69.3% | 84.3% | 2.99 | 40.7% |
| CodeVerify (oracle free) | 267 | 52.4% | 73.8% | 91.4% | 2.37 | 33.7% |

Pseudo oracle flags the program as wrong on at least one input: 94.1% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 33.9%
* syn_len: 8.8%
* line_pos: 7.7%
* prog_pseudo_fail_frac: 5.4%
* pseudo_rank: 4.8%
* pseudo_dstar: 4.5%
* prog_n_exec: 4.3%
* syn_binop: 4.3%
* pseudo_ochiai: 4.0%
* pseudo_ep_ratio: 3.5%

Top features, ranker with tests:

* cons_line_frac: 35.4%
* syn_len: 9.1%
* sbfl_rank: 7.4%
* line_pos: 6.7%
* sbfl_dstar: 6.1%
* sbfl_ochiai: 5.7%
* prog_n_exec: 4.0%
* sbfl_tarantula: 4.0%
* syn_depth: 3.2%
* syn_binop: 3.1%
