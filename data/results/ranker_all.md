Pool setting: all. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1149 | 52.7% | 82.3% | 93.6% | 2.27 | 32.5% |
| Ochiai (tests) | 1149 | 63.2% | 91.2% | 97.2% | 1.7 | 25.6% |
| DStar (tests) | 1149 | 67.4% | 92.3% | 97.4% | 1.62 | 24.5% |
| Ochiai (pseudo oracle) | 1149 | 60.8% | 89.1% | 96.3% | 1.83 | 26.9% |
| Consensus only | 1149 | 81.2% | 89.4% | 95.4% | 1.66 | 23.5% |
| CodeVerify (tests) | 1149 | 82.2% | 91.9% | 97.2% | 1.48 | 21.9% |
| CodeVerify (oracle free) | 1149 | 82.3% | 92.6% | 97.3% | 1.49 | 22.2% |
| oracle free, no pseudo | 1149 | 77.6% | 91.3% | 96.4% | 1.61 | 23.3% |
| oracle free, no consensus | 1149 | 77.3% | 92.3% | 97.5% | 1.54 | 22.9% |
| oracle free, no static | 1149 | 81.1% | 92.3% | 96.9% | 1.49 | 22.5% |
| oracle free, no syntax | 1149 | 78.9% | 91.2% | 96.7% | 1.6 | 23.2% |
| oracle free, static + syntax only | 1149 | 73.0% | 90.6% | 96.7% | 1.62 | 24.1% |
| tests, no sbfl | 1149 | 77.6% | 91.3% | 96.4% | 1.61 | 23.3% |
| tests, no consensus | 1149 | 78.5% | 93.1% | 98.3% | 1.5 | 22.0% |
| tests, no static | 1149 | 81.1% | 92.4% | 96.8% | 1.51 | 22.3% |
| tests, no syntax | 1149 | 79.8% | 90.3% | 97.0% | 1.64 | 23.0% |
| tests, SBFL features only | 1149 | 64.1% | 90.9% | 97.4% | 1.77 | 25.6% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 267 | 21.0% | 47.9% | 76.0% | 4.21 | 54.3% |
| Ochiai (tests) | 267 | 36.3% | 76.4% | 89.5% | 2.54 | 35.9% |
| CodeVerify (tests) | 267 | 55.1% | 74.2% | 91.4% | 2.44 | 33.1% |
| Ochiai (pseudo oracle) | 267 | 28.5% | 70.0% | 85.8% | 3.0 | 40.5% |
| CodeVerify (oracle free) | 267 | 56.6% | 77.5% | 92.5% | 2.35 | 32.9% |

Pseudo oracle flags the program as wrong on at least one input: 92.1% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 37.9%
* syn_len: 8.8%
* line_pos: 6.4%
* pseudo_rank: 5.6%
* prog_pseudo_fail_frac: 5.3%
* pseudo_ochiai: 4.8%
* prog_n_exec: 4.0%
* pseudo_dstar: 3.9%
* pseudo_ep_ratio: 3.3%
* syn_binop: 3.0%

Top features, ranker with tests:

* cons_line_frac: 37.7%
* syn_len: 9.7%
* line_pos: 7.5%
* sbfl_rank: 6.8%
* sbfl_ochiai: 6.2%
* sbfl_dstar: 5.0%
* sbfl_tarantula: 4.7%
* prog_n_exec: 3.7%
* syn_call: 3.0%
* sbfl_ep_ratio: 2.8%
