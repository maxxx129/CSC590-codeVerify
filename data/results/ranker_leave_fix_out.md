Pool setting: leave_fix_out. Programs with 5+ executable lines.

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 1149 | 52.7% | 82.3% | 93.6% | 2.27 | 32.5% |
| Ochiai (tests) | 1149 | 63.2% | 91.2% | 97.2% | 1.7 | 25.6% |
| DStar (tests) | 1149 | 67.4% | 92.3% | 97.4% | 1.62 | 24.5% |
| Ochiai (pseudo oracle) | 1149 | 61.1% | 89.8% | 96.3% | 1.82 | 26.8% |
| Consensus only | 1149 | 78.2% | 87.8% | 95.2% | 1.75 | 24.6% |
| CodeVerify (tests) | 1149 | 81.1% | 93.0% | 96.6% | 1.47 | 22.0% |
| CodeVerify (oracle free) | 1149 | 80.1% | 92.3% | 96.5% | 1.52 | 22.7% |
| oracle free, no pseudo | 1149 | 78.1% | 90.7% | 97.1% | 1.56 | 23.0% |
| oracle free, no consensus | 1149 | 77.5% | 93.0% | 98.0% | 1.54 | 22.7% |
| oracle free, no static | 1149 | 80.9% | 92.2% | 97.1% | 1.5 | 22.3% |
| oracle free, no syntax | 1149 | 76.8% | 92.3% | 97.5% | 1.58 | 23.0% |
| oracle free, static + syntax only | 1149 | 73.0% | 90.6% | 96.7% | 1.62 | 24.1% |
| tests, no sbfl | 1149 | 78.1% | 90.7% | 97.1% | 1.56 | 23.0% |
| tests, no consensus | 1149 | 78.5% | 93.1% | 98.3% | 1.5 | 22.0% |
| tests, no static | 1149 | 80.8% | 91.9% | 96.8% | 1.5 | 22.4% |
| tests, no syntax | 1149 | 77.5% | 90.2% | 96.3% | 1.66 | 23.6% |
| tests, SBFL features only | 1149 | 64.1% | 90.9% | 97.4% | 1.77 | 25.6% |

Single line bugs only:

| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |
|---|--:|--:|--:|--:|--:|--:|
| Random order | 267 | 21.0% | 47.9% | 76.0% | 4.21 | 54.3% |
| Ochiai (tests) | 267 | 36.3% | 76.4% | 89.5% | 2.54 | 35.9% |
| CodeVerify (tests) | 267 | 56.2% | 79.4% | 91.8% | 2.21 | 31.1% |
| Ochiai (pseudo oracle) | 267 | 28.5% | 70.0% | 85.8% | 2.99 | 40.5% |
| CodeVerify (oracle free) | 267 | 56.9% | 74.2% | 89.1% | 2.49 | 34.5% |

Pseudo oracle flags the program as wrong on at least one input: 91.9% of programs.

Top features, oracle free ranker (share of total gain):

* cons_line_frac: 33.4%
* syn_len: 9.8%
* line_pos: 7.9%
* pseudo_rank: 5.3%
* pseudo_tarantula: 4.6%
* prog_pseudo_fail_frac: 4.2%
* prog_n_exec: 4.2%
* pseudo_dstar: 3.8%
* pseudo_ochiai: 3.7%
* pseudo_ep_ratio: 3.3%

Top features, ranker with tests:

* cons_line_frac: 33.4%
* syn_len: 10.8%
* line_pos: 8.4%
* sbfl_rank: 6.8%
* sbfl_ochiai: 6.1%
* sbfl_tarantula: 6.0%
* sbfl_dstar: 4.8%
* prog_n_exec: 3.5%
* sbfl_ep_ratio: 3.2%
* syn_call: 3.0%
