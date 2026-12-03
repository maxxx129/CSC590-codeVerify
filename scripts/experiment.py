"""Step 4: build features, train the line ranker, and compare with baselines.

Uses data/labeled/bugs.jsonl (localized bugs only), the traces from label.py
and the other programs for each problem (data/evaluated, data/traces).

Evaluation design
  * Cross validation is grouped by problem: the ranker is never tested on a
    problem it saw during training.
  * Ties between equal scores are broken randomly (same seed for every
    method), so no method gains or loses from tie handling.
  * The main benchmark keeps programs with at least --min-lines executable
    lines (default 5). In shorter programs even a random order finds the bug
    almost immediately, which hides real differences between methods.

Pool settings (which other programs the oracle free signals may use)
  all            every other generated program for the same problem
  cross_model    only programs written by other models
  leave_fix_out  every other program except those containing the fix that
                 produced the label; guards against the ranker relearning how
                 labels were made

Outputs (suffix = pool setting):
  data/features/lines_<pool>.csv.gz
  data/results/ranker_<pool>.json and ranker_<pool>.md
  data/models/ranker_oracle[_free].txt  (from the "all" pool run, used by the demo)

Usage: python scripts/experiment.py [--pool all] [--min-lines 5] [--rebuild-features]
"""
import argparse
import gzip
import hashlib
import json
import pickle
import sys
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cv.features import FEATURE_GROUPS, program_rows  # noqa: E402
from cv.label import normalize  # noqa: E402
from cv.static import analyze  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
SEED = 0
LGB_PARAMS = dict(objective="lambdarank", n_estimators=300, learning_rate=0.05, num_leaves=15,
                  min_child_samples=20, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                  random_state=SEED, verbose=-1, deterministic=True, force_col_wise=True, n_jobs=1)


# ---------------------------------------------------------------- features
def load_pool():
    pool = defaultdict(list)  # task -> [(model, sample, outputs, normalized code, line set)]
    for ev in sorted((D / "evaluated").glob("*.jsonl")):
        tr_file = D / "traces" / (ev.stem + ".pkl.gz")
        if not tr_file.exists():
            continue
        with gzip.open(tr_file) as f:
            traces = pickle.load(f)
        for line in open(ev):
            r = json.loads(line)
            tr = traces.get((r["task_id"], r["sample"]))
            if tr is None:
                continue
            code = normalize(r["code"]) or ""
            pool[r["task_id"]].append((r["model"], r["sample"], [t[1] for t in tr], code,
                                       {l.strip() for l in code.splitlines()}))
    return pool


def select_pool(b, candidates, mode):
    others = [p for p in candidates if (p[0], p[1]) != (b["model"], b["sample"])]
    if mode == "cross_model":
        others = [p for p in others if p[0] != b["model"]]
    elif mode == "leave_fix_out":
        added = ({l.strip() for l in b["fixed_code"].splitlines()}
                 - {l.strip() for l in b["code"].splitlines()})
        if added:
            others = [p for p in others if not added <= p[4]]
    return others


def build_features(mode):
    bugs = [json.loads(l) for l in open(D / "labeled" / "bugs.jsonl")]
    bugs = [b for b in bugs if b["category"] == "localized"]
    with gzip.open(D / "labeled" / "traces.pkl.gz") as f:
        bug_traces = pickle.load(f)
    pool = load_pool()

    # static analysis is slow, so cache it, keyed by the exact list of programs
    codes = [b["code"] for b in bugs]
    key = hashlib.sha256("\0".join(codes).encode()).hexdigest()
    static_cache = D / "features" / "static.pkl.gz"
    static = None
    if static_cache.exists():
        with gzip.open(static_cache) as f:
            cached = pickle.load(f)
        if isinstance(cached, dict) and cached.get("key") == key:
            static = cached["static"]
    if static is None:
        print(f"{len(bugs)} localized bugs; running static analysis...", flush=True)
        static = analyze(codes)
        static_cache.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(static_cache, "wb") as f:
            pickle.dump({"key": key, "static": static}, f)

    rows = []
    for b, st in zip(bugs, static):
        key = (b["task_id"], b["model"], b["sample"])
        if key not in bug_traces:
            continue
        others = select_pool(b, pool[b["task_id"]], mode)
        n_tests = len(bug_traces[key])
        outs = [p[2] for p in others if len(p[2]) == n_tests]
        rows.extend(program_rows(b, bug_traces[key], outs, [p[3] for p in others], st))
    df = pd.DataFrame(rows)
    df.to_csv(D / "features" / f"lines_{mode}.csv.gz", index=False)
    return df


# ---------------------------------------------------------------- metrics
def program_ranks(df, score_col):
    """Rank of the best placed bug line per program, ties broken randomly."""
    noise = np.random.default_rng(SEED).random(len(df)) * 1e-9
    s_all = df[score_col].to_numpy() + noise
    out = []
    for pid, idx in df.groupby("pid", sort=False).indices.items():
        s = s_all[idx]
        lab = df["label"].to_numpy()[idx].astype(bool)
        if not lab.any():
            continue
        rank = int((s > s[lab].max()).sum()) + 1
        out.append({"pid": pid, "model": df["model"].iat[idx[0]], "rank": rank, "n": len(idx)})
    return pd.DataFrame(out)


def summarize(r):
    return {"programs": int(len(r)),
            "top1": round(float(100 * (r["rank"] <= 1).mean()), 1),
            "top3": round(float(100 * (r["rank"] <= 3).mean()), 1),
            "top5": round(float(100 * (r["rank"] <= 5).mean()), 1),
            "mean_rank": round(float(r["rank"].mean()), 2),
            "exam": round(float(100 * (r["rank"] / r["n"]).mean()), 1)}


# ---------------------------------------------------------------- ranker
def cv_scores(df, features, folds=5):
    import lightgbm as lgb
    from sklearn.model_selection import GroupKFold
    scores = np.zeros(len(df))
    for tr_idx, te_idx in GroupKFold(n_splits=folds).split(df, groups=df["task_id"]):
        tr = df.iloc[tr_idx]
        model = lgb.LGBMRanker(**LGB_PARAMS)
        model.fit(tr[features], tr["label"], group=tr.groupby("pid", sort=False).size().to_numpy())
        scores[te_idx] = model.predict(df.iloc[te_idx][features])
    return scores


def fit_all(df, features, save_as=None):
    """Train on every program; return feature importance and optionally save."""
    import lightgbm as lgb
    model = lgb.LGBMRanker(**{**LGB_PARAMS, "importance_type": "gain"})
    model.fit(df[features], df["label"], group=df.groupby("pid", sort=False).size().to_numpy())
    if save_as:
        (D / "models").mkdir(parents=True, exist_ok=True)
        model.booster_.save_model(str(D / "models" / f"{save_as}.txt"))
        json.dump(features, open(D / "models" / f"{save_as}.features.json", "w"))
    imp = pd.Series(model.feature_importances_, index=features)
    return (100 * imp / imp.sum()).sort_values(ascending=False).round(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="all", choices=["all", "cross_model", "leave_fix_out"])
    ap.add_argument("--min-lines", type=int, default=5)
    ap.add_argument("--rebuild-features", action="store_true")
    a = ap.parse_args()
    feat_file = D / "features" / f"lines_{a.pool}.csv.gz"
    df = build_features(a.pool) if a.rebuild_features or not feat_file.exists() else pd.read_csv(feat_file)
    df = df.sort_values(["pid", "line"], kind="stable").reset_index(drop=True)

    n_exec = df.groupby("pid")["line"].transform("size")
    n_all = df["pid"].nunique()
    df = df[n_exec >= a.min_lines].reset_index(drop=True)  # main benchmark
    feats = [c for c in df.columns if any(f(c) for f in FEATURE_GROUPS.values())]
    grp = {g: [c for c in feats if f(c)] for g, f in FEATURE_GROUPS.items()}
    print(f"pool={a.pool}: {df['pid'].nunique()} of {n_all} programs have {a.min_lines}+ executable "
          f"lines; {len(df)} lines, {df['task_id'].nunique()} problems, {len(feats)} features")

    df["random"] = 0.0
    df["_cons"] = -df["cons_line_frac"]
    oracle = [c for c in feats if c not in grp["pseudo"]]
    free = [c for c in feats if c not in grp["sbfl"]]
    results = {}

    def run(name, score_col):
        r = program_ranks(df, score_col)
        results[name] = {**summarize(r), "_ranks": r}
        v = results[name]
        print(f"  {name:<40} n={v['programs']:<5} Top1 {v['top1']:>5}%  Top3 {v['top3']:>5}%  "
              f"Top5 {v['top5']:>5}%  mean rank {v['mean_rank']:>5}  EXAM {v['exam']:>5}%", flush=True)

    print("Baselines")
    run("Random order", "random")
    run("Ochiai (tests)", "sbfl_ochiai")
    run("DStar (tests)", "sbfl_dstar")
    run("Ochiai (pseudo oracle)", "pseudo_ochiai")
    run("Consensus only", "_cons")
    print("Learned ranker")
    df["rk_oracle"] = cv_scores(df, oracle)
    run("CodeVerify (tests)", "rk_oracle")
    df["rk_free"] = cv_scores(df, free)
    run("CodeVerify (oracle free)", "rk_free")
    print("Ablations, oracle free ranker")
    for g in ["pseudo", "consensus", "static", "syntax"]:
        df["_abl"] = cv_scores(df, [c for c in free if c not in grp[g]])
        run(f"oracle free, no {g}", "_abl")
    df["_abl"] = cv_scores(df, [c for c in free if c not in grp["consensus"] + grp["pseudo"]])
    run("oracle free, static + syntax only", "_abl")
    print("Ablations, ranker with tests")
    for g in ["sbfl", "consensus", "static", "syntax"]:
        df["_abl"] = cv_scores(df, [c for c in oracle if c not in grp[g]])
        run(f"tests, no {g}", "_abl")
    df["_abl"] = cv_scores(df, grp["sbfl"] + ["prog_fail_frac"])
    run("tests, SBFL features only", "_abl")

    main_systems = ["Random order", "Ochiai (tests)", "CodeVerify (tests)",
                    "Ochiai (pseudo oracle)", "CodeVerify (oracle free)"]
    n_bug = df.groupby("pid")["label"].sum()
    single = set(n_bug[n_bug == 1].index)
    subset = {}
    print("Subset: single line bugs")
    for name in main_systems:
        r = results[name]["_ranks"]
        subset[name] = summarize(r[r["pid"].isin(single)])
        v = subset[name]
        print(f"  {name:<40} n={v['programs']:<5} Top1 {v['top1']:>5}%  Top3 {v['top3']:>5}%  "
              f"Top5 {v['top5']:>5}%  EXAM {v['exam']:>5}%")
    per_model = {n: {m: summarize(g) for m, g in results[n]["_ranks"].groupby("model")}
                 for n in main_systems}

    # per program ranks of the main systems, for head to head comparisons
    ranks = None
    for name in main_systems:
        r = results[name]["_ranks"][["pid", "rank", "n"]].rename(columns={"rank": name})
        ranks = r if ranks is None else ranks.merge(r[["pid", name]], on="pid")
    ranks["n_bug_lines"] = ranks["pid"].map(n_bug)
    (D / "results").mkdir(parents=True, exist_ok=True)
    ranks.to_csv(D / "results" / f"ranks_{a.pool}.csv", index=False)

    prog = df.groupby("pid").first()
    detect = round(float(100 * (prog["prog_pseudo_fail_frac"] > 0).mean()), 1)
    save = a.pool == "all"
    imp_free = fit_all(df, free, "ranker_oracle_free" if save else None)
    imp_oracle = fit_all(df, oracle, "ranker_oracle" if save else None)

    out = D / "results"
    out.mkdir(parents=True, exist_ok=True)
    clean = {k: {kk: vv for kk, vv in v.items() if kk != "_ranks"} for k, v in results.items()}
    json.dump({"pool": a.pool, "min_lines": a.min_lines, "overall": clean,
               "single_line_bugs": subset, "per_model": per_model,
               "pseudo_oracle_detects_failure_pct": detect,
               "importance_oracle_free": imp_free.head(15).to_dict(),
               "importance_tests": imp_oracle.head(15).to_dict()},
              open(out / f"ranker_{a.pool}.json", "w"), indent=2)

    hdr = ["| System | Programs | Top 1 | Top 3 | Top 5 | Mean rank | EXAM |",
           "|---|--:|--:|--:|--:|--:|--:|"]
    row = lambda k, v: (f"| {k} | {v['programs']} | {v['top1']}% | {v['top3']}% | "  # noqa: E731
                        f"{v['top5']}% | {v['mean_rank']} | {v['exam']}% |")
    md = [f"Pool setting: {a.pool}. Programs with {a.min_lines}+ executable lines.", ""] + hdr
    md += [row(k, v) for k, v in clean.items()]
    md += ["", "Single line bugs only:", ""] + hdr + [row(k, v) for k, v in subset.items()]
    md += ["", f"Pseudo oracle flags the program as wrong on at least one input: {detect}% of programs.",
           "", "Top features, oracle free ranker (share of total gain):", ""]
    md += [f"* {k}: {v}%" for k, v in imp_free.head(10).items()]
    md += ["", "Top features, ranker with tests:", ""]
    md += [f"* {k}: {v}%" for k, v in imp_oracle.head(10).items()]
    (out / f"ranker_{a.pool}.md").write_text("\n".join(md) + "\n")
    print(f"\npseudo oracle detects failure in {detect}% of programs")
    print(f"written to data/results/ranker_{a.pool}.md")


if __name__ == "__main__":
    main()
