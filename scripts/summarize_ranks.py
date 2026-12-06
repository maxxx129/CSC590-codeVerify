"""Show how the headline numbers come from the per program results.

Each row of data/results/ranks_<pool>.csv is one benchmark program: the rank
each method gave to the true bug line (1 = ranked first). Top 1 is simply the
share of rows where that rank is 1.

  python scripts/summarize_ranks.py
  python scripts/summarize_ranks.py --program "evalplus:starcoder_temp_0.2|HumanEval/0|1"
"""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
METHODS = ["Random order", "Ochiai (tests)", "Ochiai (pseudo oracle)", "CodeVerify (tests)", "CodeVerify (oracle free)"]


def table(df, title):
    print(f"\n{title}: {len(df)} programs")
    print(f"  {'method':28s} {'Top 1':>7s} {'Top 3':>7s} {'Top 5':>7s}")
    for m in METHODS:
        r = df[m]
        print(f"  {m:28s} {100 * (r <= 1).mean():6.1f}% {100 * (r <= 3).mean():6.1f}% {100 * (r <= 5).mean():6.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="leave_fix_out")
    ap.add_argument("--program", help="show the row for one program, e.g. 'evalplus:starcoder_temp_0.2|HumanEval/0|1'")
    a = ap.parse_args()
    df = pd.read_csv(ROOT / f"data/results/ranks_{a.pool}.csv")
    if a.program:
        row = df[df.pid == a.program]
        if row.empty:
            print("program not found")
            return
        r = row.iloc[0]
        print(f"program {r.pid}: {r.n} executable lines, {r.n_bug_lines} bug line(s)")
        for m in METHODS:
            print(f"  {m:28s} ranked the bug line at position {r[m]}")
        return
    table(df, "All benchmark programs")
    table(df[df.n_bug_lines == 1], "Single line bugs")


if __name__ == "__main__":
    main()
