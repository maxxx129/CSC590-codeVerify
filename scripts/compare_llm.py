"""Head to head: LLM localization variants versus the CodeVerify ranker.

Every system is scored on exactly the same programs with the same labels
(taken from the feature file, so non executable bug lines are mapped the same
way). Lines an LLM did not list are placed after the listed ones in random
order, the same tie rule the ranker evaluation uses.

LLM variants found in data/results (any that exist are included):
  tests, code_only, evidence (CodeVerify evidence), renamed (identifiers renamed)

Also reports:
  * CodeVerify + LLM answer as a ranker feature
  * cost cascade: CodeVerify ranks every program for free and only the programs
    where it is least confident (smallest score margin between its top two
    lines) are sent to the LLM; accuracy as a function of the share sent
  * paired Wilcoxon signed rank tests on per program ranks

Usage: python scripts/compare_llm.py --model anthropic:claude-haiku-5-5 [--pool leave_fix_out]
"""
import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cv.features import FEATURE_GROUPS  # noqa: E402
from experiment import cv_scores, program_ranks, summarize  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
VARIANTS = {"tests": "LLM with failing tests", "code_only": "LLM code only",
            "evidence": "LLM + CodeVerify evidence", "renamed": "LLM code only, renamed code"}
STRONG = ("gpt-4", "chatgpt", "anthropic")


def load_answers(tag):
    out = {}
    for v in VARIANTS:
        f = D / "results" / f"llm_baseline_{tag}{'' if v == 'tests' else '_' + v}.jsonl"
        if f.exists():
            out[v] = {json.loads(l)["pid"]: json.loads(l)["predicted"] for l in open(f)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--pool", default="leave_fix_out")
    ap.add_argument("--features", help="feature file (default data/features/lines_<pool>.csv.gz)")
    ap.add_argument("--min-lines", type=int, default=5)
    a = ap.parse_args()
    tag = a.model.replace(":", "__").replace("/", "_")
    short = a.model.split(":")[1]
    answers = load_answers(tag)
    common = set.intersection(*(set(v) for v in answers.values()))

    df = pd.read_csv(a.features or D / "features" / f"lines_{a.pool}.csv.gz")
    df = df.sort_values(["pid", "line"], kind="stable").reset_index(drop=True)
    df = df[df.groupby("pid")["line"].transform("size") >= a.min_lines]
    df = df[df["pid"].isin(common)].reset_index(drop=True)
    print(f"{df['pid'].nunique()} programs answered by every LLM variant ({', '.join(answers)}); "
          f"pool {a.pool}")

    cols = {}
    for v, ans in answers.items():
        def pos(row, ans=ans):
            listed = list(dict.fromkeys(ans.get(row.pid, [])))
            return listed.index(row.line) + 1 if row.line in listed else 6
        p = np.array([pos(r) for r in df[["pid", "line"]].itertuples()])
        df[f"pos_{v}"] = p
        df[f"llm_{v}"] = -p
        cols[f"{VARIANTS[v]} ({short})"] = f"llm_{v}"

    feats = [c for c in df.columns if any(f(c) for f in FEATURE_GROUPS.values())]
    grp = {g: [c for c in feats if f(c)] for g, f in FEATURE_GROUPS.items()}
    free = [c for c in feats if c not in grp["sbfl"]]
    oracle = [c for c in feats if c not in grp["pseudo"]]
    df["rk_free"] = cv_scores(df, free)
    df["rk_oracle"] = cv_scores(df, oracle)
    systems = {"Random order": None, "Ochiai (tests)": "sbfl_ochiai",
               "CodeVerify oracle free": "rk_free", "CodeVerify with tests": "rk_oracle", **cols}
    df["random"] = 0.0
    systems["Random order"] = "random"
    if "code_only" in answers:
        df["llm_listed"] = (df["pos_code_only"] <= 5).astype(int)
        df["rk_free_llm"] = cv_scores(df, free + ["pos_code_only", "llm_listed"])
        systems[f"CodeVerify oracle free + LLM code only answer as feature"] = "rk_free_llm"

    n_bug = df.groupby("pid")["label"].sum()
    single = set(n_bug[n_bug == 1].index)
    models = df.groupby("pid")["model"].first()
    strong = set(models[models.str.contains("|".join(STRONG))].index)
    subsets = {"all": None, "single line bugs": single, "bugs from strong models": strong}
    ranks, out = {}, {s: {} for s in subsets}
    for name, col in systems.items():
        r = program_ranks(df, col)
        ranks[name] = r.set_index("pid")
        for s, pids in subsets.items():
            out[s][name] = summarize(r if pids is None else r[r["pid"].isin(pids)])

    # cost cascade: least confident programs go to the LLM
    cascade = {}
    for v in [k for k in ("code_only", "evidence") if k in answers]:
        llm_name = f"{VARIANTS[v]} ({short})"
        margin = {}
        for pid, g in df.groupby("pid"):
            s = np.sort(g["rk_free"].to_numpy())[::-1]
            margin[pid] = s[0] - s[1] if len(s) > 1 else np.inf
        order = sorted(margin, key=margin.get)  # least confident first
        rk, rl = ranks["CodeVerify oracle free"]["rank"], ranks[llm_name]["rank"]
        curve = []
        for share in [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]:
            k = round(len(order) * share / 100)
            sent = set(order[:k])
            r = np.array([rl[p] if p in sent else rk[p] for p in order])
            curve.append({"share_sent_to_llm": share, "top1": round(float(100 * (r <= 1).mean()), 1),
                          "top3": round(float(100 * (r <= 3).mean()), 1)})
        either = round(float(100 * ((rk <= 1) | (rl.reindex(rk.index) <= 1)).mean()), 1)
        cascade[llm_name] = {"curve": curve, "either_top1": either}

    from scipy.stats import wilcoxon
    paired = {}
    for x_name in [n for n in cols]:
        for y_name in ["CodeVerify oracle free"] + ([f"{VARIANTS['code_only']} ({short})"]
                                                   if x_name != f"{VARIANTS['code_only']} ({short})"
                                                   and "code_only" in answers else []):
            x, y = ranks[x_name]["rank"], ranks[y_name]["rank"].reindex(ranks[x_name].index)
            diff = (x - y).to_numpy()
            nz = diff[diff != 0]
            p = float(wilcoxon(nz).pvalue) if len(nz) else 1.0
            paired[f"{x_name} vs {y_name}"] = {"first better": int((diff < 0).sum()),
                                               "same": int((diff == 0).sum()),
                                               "second better": int((diff > 0).sum()),
                                               "wilcoxon_p": p}

    for s, block in out.items():
        print(f"\n{s}")
        for name, v in block.items():
            print(f"  {name:<58} n={v['programs']:<5} Top1 {v['top1']:>5}%  Top3 {v['top3']:>5}%  "
                  f"Top5 {v['top5']:>5}%  EXAM {v['exam']:>5}%")
    print("\npaired comparisons (per program rank of the bug line):")
    for k, v in paired.items():
        print(f"  {k}: {v}")

    # Top 1 specifically: McNemar exact test on which system puts the bug first
    from scipy.stats import binomtest
    mcnemar = {}
    names = list(cols)
    co = f"{VARIANTS['code_only']} ({short})"
    pairs = [(n, co) for n in names if n != co and co in names]
    pairs += [(n, "CodeVerify oracle free") for n in names]
    for x_name, y_name in pairs:
        for s_name, pids in (("all", None), ("single line bugs", single)):
            x, y = ranks[x_name]["rank"], ranks[y_name]["rank"].reindex(ranks[x_name].index)
            if pids is not None:
                x, y = x[x.index.isin(pids)], y[y.index.isin(pids)]
            only_x, only_y = int(((x <= 1) & (y > 1)).sum()), int(((y <= 1) & (x > 1)).sum())
            n = only_x + only_y
            p = float(binomtest(only_x, n, 0.5).pvalue) if n else 1.0
            mcnemar[f"{x_name} vs {y_name}, {s_name}"] = {"only first top 1": only_x,
                                                          "only second top 1": only_y, "p": p}
    print("\nTop 1 McNemar tests:")
    for k, v in mcnemar.items():
        print(f"  {k}: {v}")
    for k, v in cascade.items():
        print(f"\ncascade with {k} (Top 1 by share of programs sent to the LLM):")
        print("  " + "  ".join(f"{c['share_sent_to_llm']}%:{c['top1']}" for c in v["curve"]))
        print(f"  either system right (upper bound for any combination): {v['either_top1']}%")

    res = D / "results"
    json.dump({"model": a.model, "pool": a.pool, **out, "paired": paired, "mcnemar_top1": mcnemar,
               "cascade": cascade},
              open(res / f"compare_llm_{tag}_{a.pool}.json", "w"), indent=2)
    hdr = ["| System | Programs | Top 1 | Top 3 | Top 5 | EXAM |", "|---|--:|--:|--:|--:|--:|"]
    md = [f"LLM comparison, {a.model}, pool setting {a.pool}.", ""]
    for s, block in out.items():
        md += [f"{s}:", ""] + hdr
        md += [f"| {k} | {v['programs']} | {v['top1']}% | {v['top3']}% | {v['top5']}% | {v['exam']}% |"
               for k, v in block.items()] + [""]
    md += ["Paired comparisons (Wilcoxon signed rank test on per program ranks):", ""]
    md += [f"* {k}: first better on {v['first better']}, same on {v['same']}, second better on "
           f"{v['second better']} (p = {v['wilcoxon_p']:.2g})" for k, v in paired.items()]
    md += ["", "Top 1 McNemar tests (programs where only one system ranks the bug first):", ""]
    md += [f"* {k}: only first {v['only first top 1']}, only second {v['only second top 1']} "
           f"(p = {v['p']:.2g})" for k, v in mcnemar.items()]
    for k, v in cascade.items():
        md += ["", f"Cascade with {k}: Top 1 when the least confident share of programs goes to the LLM", "",
               "| Share sent to LLM | Top 1 | Top 3 |", "|--:|--:|--:|"]
        md += [f"| {c['share_sent_to_llm']}% | {c['top1']}% | {c['top3']}% |" for c in v["curve"]]
        md += ["", f"Either system right: {v['either_top1']}%"]
    (res / f"compare_llm_{tag}_{a.pool}.md").write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
