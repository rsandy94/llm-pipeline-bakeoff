"""Analysis: everything is computed from cached responses (zero API calls). Deterministic (seeded bootstrap).

Outputs (results/):
  scores_generation.csv  scores_edits.csv  judge_pairwise.csv  judge_defect.csv  costs.csv
  headline.csv           fault x condition x config: baseline, condition, delta, CI, noise, winner flip prob
  noise.csv              N0: per-config spread across repeats; how often the winner differs between two repeats
  f1_truncation.csv f3_edits.csv f4_pairwise.csv f4_defects.csv f5_extraction.csv fig*.csv  summary.md

Definitions
  winner      : config with the highest mean role_acc_all among gen_configs (A, B, Bminus, C) for that condition.
  delta       : condition mean - baseline mean, paired by table (bootstrap resamples tables, repeats averaged first).
  noise_sd    : SD across repeats of the per-repeat mean score (N0), on the same table set as the comparison.
  beyond_noise: 95% bootstrap CI of delta excludes 0 AND |delta| > 2 * noise_sd of that config.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import edits as ed
import judge as jg
from common import ROOT, load_config, safe, write_json
from ledger import Ledger
from score import score_generation

BASE = dict(extractor="fenced", postpass="none", tolerant=False)


# ---------------------------------------------------------------- statistics
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def top_or_tie(scores):
    """Name of the single highest-scoring config, or "tie" when the top score is shared (no alphabetical pick)."""
    s = pd.Series(scores).dropna()
    if s.empty:
        return None
    top = s[np.isclose(s.astype(float), float(s.max()), rtol=0, atol=1e-9)].index
    return top[0] if len(top) == 1 else "tie"


def matrix(df, configs, value, unit):
    return df.pivot_table(index=unit, columns="config", values=value, aggfunc="mean").reindex(columns=configs)


def compare(X, B, configs, value, unit, n_boot, seed):
    """Paired bootstrap over units (tables/cases). Returns DataFrame, one row per config."""
    mx, mb = matrix(X, configs, value, unit), matrix(B, configs, value, unit)
    units = sorted(set(mx.dropna(how="all").index) & set(mb.dropna(how="all").index))
    cfgs = [c for c in configs if mx[c].notna().any() and mb[c].notna().any()]
    if not units or not cfgs:
        return pd.DataFrame()
    ax, ab = mx.loc[units, cfgs].to_numpy(float), mb.loc[units, cfgs].to_numpy(float)
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, len(units), (n_boot, len(units)))
    bx, bb = np.nanmean(ax[idx], axis=1), np.nanmean(ab[idx], axis=1)
    d = bx - bb
    wx, wb = bx.argmax(1), bb.argmax(1)
    rows = []
    for k, c in enumerate(cfgs):
        rows.append(dict(config=c, baseline=np.nanmean(ab[:, k]), cond_score=np.nanmean(ax[:, k]),
                         delta=np.nanmean(ax[:, k]) - np.nanmean(ab[:, k]),
                         ci_lo=np.percentile(d[:, k], 2.5), ci_hi=np.percentile(d[:, k], 97.5),
                         p_win_baseline=(wb == k).mean(), p_win_condition=(wx == k).mean(),
                         n_units=len(units)))
    out = pd.DataFrame(rows)
    out["winner_baseline"] = top_or_tie(out.set_index("config")["baseline"])
    out["winner_condition"] = top_or_tie(out.set_index("config")["cond_score"])
    out["p_winner_flip"] = float((wx != wb).mean())
    return out


def noise_table(B, configs, value):
    """N0 on the baseline df: per-config SD across repeats, winner per repeat, flip rate between repeat pairs."""
    per = B.groupby(["config", "repeat"])[value].mean().unstack("repeat").reindex(configs)
    sd = per.std(axis=1, ddof=1)
    winners = per.idxmax(axis=0)
    reps = list(per.columns)
    pairs = [(a, b) for i, a in enumerate(reps) for b in reps[i + 1:]]
    flips = np.mean([winners[a] != winners[b] for a, b in pairs]) if pairs else float("nan")
    rows = [dict(config=c, mean=per.loc[c].mean(), noise_sd=sd[c], min_repeat=per.loc[c].min(),
                 max_repeat=per.loc[c].max()) for c in per.index if per.loc[c].notna().any()]
    return pd.DataFrame(rows), dict(winner_by_repeat={int(k): v for k, v in winners.items()}, flip_rate=flips)


def headline_rows(fault, cond_name, cmp, noise):
    if cmp.empty:
        return []
    sd = noise.set_index("config")["noise_sd"] if len(noise) else pd.Series(dtype=float)
    rows = []
    for _, r in cmp.iterrows():
        s = sd.get(r["config"], float("nan"))
        beyond = bool((r["ci_lo"] > 0 or r["ci_hi"] < 0) and abs(r["delta"]) > 2 * s) if s == s else None
        rows.append(dict(fault=fault, condition=cond_name, **r.to_dict(), noise_sd=s, beyond_noise=beyond))
    return rows


# ---------------------------------------------------------------- tables
def build_tables(run_dirs, out=None):
    out = Path(out or ROOT / "results")
    out.mkdir(exist_ok=True)
    G = score_generation(run_dirs)
    E = ed.score_edits(run_dirs)
    P, D = jg.pairwise_table(run_dirs), jg.defect_table(run_dirs)
    rows = []
    for rd in run_dirs:
        p = Path(rd) / "costs.jsonl"
        if p.exists():
            rows += Ledger(p, 1e9).rows()
    C = pd.DataFrame(rows)
    for name, df in (("scores_generation", G), ("scores_edits", E), ("judge_pairwise", P), ("judge_defect", D),
                     ("costs", C)):
        df.to_csv(out / f"{name}.csv", index=False, float_format="%.6f")
    return G, E, P, D, C


def sel(G, **kw):
    m = pd.Series(True, index=G.index)
    for k, v in kw.items():
        m &= (G[k].isin(v) if isinstance(v, (list, tuple, set)) else G[k] == v)
    return G[m]


def b_thinking_estimate(G, out):
    """ESTIMATE of B's thinking tokens per case: output_tokens(B) - output_tokens(B-) on the same table, cap and repeat.
    Haiku's usage block has no separate thinking count, so this is an estimate (B- may also write a slightly different
    YAML). When B was truncated its output_tokens equals the cap, so the estimate is then a LOWER bound."""
    s = G[(G.extractor == "fenced") & (G.postpass == "none") & (~G.tolerant) & G.config.isin(["B", "Bminus"])]
    b = s[s.config == "B"].set_index(["table", "cap", "repeat"])
    m = s[s.config == "Bminus"].set_index(["table", "cap", "repeat"])
    j = b[["wide", "output_tokens", "truncated"]].rename(columns={"output_tokens": "output_tokens_B"}).join(
        m[["output_tokens"]].rename(columns={"output_tokens": "output_tokens_Bminus"}), how="inner").reset_index()
    d = pd.DataFrame(dict(table=j.table, cap=j.cap, repeat=j.repeat, table_type=np.where(j.wide, "wide", "normal"),
                          output_tokens_B=j.output_tokens_B, output_tokens_Bminus=j.output_tokens_Bminus,
                          est_thinking_tokens=j.output_tokens_B - j.output_tokens_Bminus, b_truncated=j.truncated))
    d = d.sort_values(["cap", "table", "repeat"]).reset_index(drop=True)
    d.to_csv(out / "b_thinking_estimate.csv", index=False, float_format="%.6f")
    return d


def analyze(G, E, P, D, C, cfg, out=None):
    out = Path(out or ROOT / "results")
    nb, seed, V = cfg["bootstrap_iters"], cfg["seed"], "role_acc_all"
    cfgs = cfg["gen_configs"]
    H, notes = [], {}
    base = sel(G, **BASE, cap="generous", config=cfgs)
    # ---- N0
    if len(base):
        nz, nmeta = noise_table(base, cfgs, V)
        nz.to_csv(out / "noise.csv", index=False, float_format="%.6f")
        notes["N0"] = (nz, nmeta)
    else:
        nz, nmeta = pd.DataFrame(), {}
    # ---- F1 shared cap on wide tables
    bw = sel(base, wide=True)
    f1 = sel(G, **BASE, cap="shared", config=cfgs, wide=True)
    f1_tr = []
    if len(f1) and len(bw):
        nzw, _ = noise_table(bw, cfgs, V)
        H += headline_rows("F1 shared token cap", "shared vs generous (wide tables)", compare(f1, bw, cfgs, V, "table", nb, seed), nzw)
        for config in cfgs + ["Aplus"]:
            for cap in ("generous", "shared"):
                s = sel(G, **BASE, cap=cap, config=config, wide=True)
                if not len(s):
                    continue
                n = len(s)
                k_tr, k_pt, k_p = int(s.truncated.sum()), int(s.parsed_truncated.sum()), int(s.parsed.sum())
                f1_tr.append(dict(config=config, cap=cap, n=n, truncated=k_tr / n, truncated_lo=wilson(k_tr, n)[0],
                                  truncated_hi=wilson(k_tr, n)[1], parses_but_truncated=k_pt / n, parse_rate=k_p / n,
                                  coverage=s.coverage.mean(), role_acc_all=s[V].mean(),
                                  mean_output_tokens=s.output_tokens.mean(), mean_reasoning_tokens=s.reasoning_tokens.mean()))
        f1_tr = pd.DataFrame(f1_tr)
        est = b_thinking_estimate(G, out)
        for col in ("est_thinking_tokens", "est_thinking_n_pairs", "est_thinking_is_lower_bound"):
            f1_tr[col] = np.nan if col != "est_thinking_is_lower_bound" else None
        for i, r in f1_tr.iterrows():
            m = est[(est.table_type == "wide") & (est.cap == r["cap"])]
            if r["config"] == "B" and len(m):
                f1_tr.loc[i, "est_thinking_tokens"] = m.est_thinking_tokens.mean()
                f1_tr.loc[i, "est_thinking_n_pairs"] = len(m)
                f1_tr.loc[i, "est_thinking_is_lower_bound"] = bool(m.b_truncated.any())
        f1_tr.to_csv(out / "f1_truncation.csv", index=False, float_format="%.6f")
        f1_tr = f1_tr.to_dict("records")
        # replication pairs: B vs Bminus, Aplus vs A
        rep = []
        for a, b in (("B", "Bminus"), ("Aplus", "A")):
            for cap in ("generous", "shared"):
                x, y = sel(G, **BASE, cap=cap, config=a, wide=True), sel(G, **BASE, cap=cap, config=b, wide=True)
                if len(x) and len(y):
                    rep.append(dict(pair=f"{a} vs {b}", cap=cap, truncated_a=x.truncated.mean(), truncated_b=y.truncated.mean(),
                                    coverage_a=x.coverage.mean(), coverage_b=y.coverage.mean(),
                                    score_a=x[V].mean(), score_b=y[V].mean()))
        pd.DataFrame(rep).to_csv(out / "f1_replication.csv", index=False, float_format="%.6f")
    # coverage vs width (fig2)
    cov = G[(G.extractor == "fenced") & (G.postpass == "none") & (~G.tolerant) & G.config.isin(cfgs)]
    if len(cov):
        cov.groupby(["config", "cap", "table", "n_cols"], as_index=False).agg(coverage=("coverage", "mean"),
                                                                          truncated=("truncated", "mean")) \
            .to_csv(out / "fig2.csv", index=False, float_format="%.6f")
    # ---- F2 post-pass
    for lst in ("narrow", "medium", "broad"):
        x = sel(G, extractor="fenced", postpass=lst, tolerant=False, cap="generous", config=cfgs)
        if len(x) and len(base):
            H += headline_rows("F2 heuristic post-pass", f"post-pass {lst} list", compare(x, base, cfgs, V, "table", nb, seed), nz)
    f2 = []
    for lst in ("none", "narrow", "medium", "broad"):
        for config in cfgs:
            s = sel(G, extractor="fenced", postpass=lst, tolerant=False, cap="generous", config=config)
            if len(s):
                f2.append(dict(config=config, postpass=lst, role_acc_all=s[V].mean(), c2w=s.c2w.sum(), w2c=s.w2c.sum()))
    pd.DataFrame(f2).to_csv(out / "fig3.csv", index=False, float_format="%.6f")
    # ---- F5 extraction
    f5 = []
    for mode in ("strict", "fenced", "lenient"):
        for config in cfgs:
            s = sel(G, extractor=mode, postpass="none", tolerant=False, cap="generous", config=config)
            if len(s):
                lo, hi = wilson(int(s.parsed.sum()), len(s))
                f5.append(dict(extractor=mode, config=config, n=len(s), parse_rate=s.parsed.mean(), parse_lo=lo, parse_hi=hi,
                               role_acc_all=s[V].mean()))
    pd.DataFrame(f5).to_csv(out / "f5_extraction.csv", index=False, float_format="%.6f")
    # ---- post-freeze: `fenced+repair` vs `fenced` (reporting only; the headline extractor stays `fenced`)
    rp = []
    for config in cfgs:
        f = sel(G, extractor="fenced", postpass="none", tolerant=False, cap="generous", config=config)
        r = sel(G, extractor="fenced+repair", postpass="none", tolerant=False, cap="generous", config=config)
        if not (len(f) and len(r)):
            continue
        m = f[["key", "wide", "parsed", V]].merge(r[["key", "parsed", V, "repaired_lines"]], on="key", suffixes=("_f", "_r"))
        for ttype in ("all", "normal", "wide"):
            s = m if ttype == "all" else m[m.wide == (ttype == "wide")]
            if not len(s):
                continue
            ok = s[s.parsed_r]
            rp.append(dict(config=config, table_type=ttype, n=len(s),
                           parse_rate_fenced=s.parsed_f.mean(), parse_rate_repair=s.parsed_r.mean(),
                           role_acc_fenced=s[f"{V}_f"].mean(), role_acc_repair=s[f"{V}_r"].mean(),
                           role_acc_repair_parsed_only=ok[f"{V}_r"].mean() if len(ok) else float("nan"),
                           runs_repaired=int((s.repaired_lines > 0).sum()), runs_fixed=int((~s.parsed_f & s.parsed_r).sum()),
                           runs_newly_broken=int((s.parsed_f & ~s.parsed_r).sum()),
                           delta_role_acc=s[f"{V}_r"].mean() - s[f"{V}_f"].mean()))
    pd.DataFrame(rp).to_csv(out / "f5_repair.csv", index=False, float_format="%.6f")
    xr = sel(G, extractor="fenced+repair", postpass="none", tolerant=False, cap="generous", config=cfgs)
    if len(xr) and len(base):
        cmpr = pd.DataFrame(headline_rows("Post-freeze", "fenced+repair vs fenced", compare(xr, base, cfgs, V, "table", nb, seed), nz))
        nzr, nmr = noise_table(xr, cfgs, V)
        cmpr["noise_sd_under_repair"] = cmpr.config.map(nzr.set_index("config")["noise_sd"])
        cmpr["winner_by_repeat_under_repair"] = str(nmr["winner_by_repeat"])
        cmpr["repeat_pair_flip_rate_under_repair"] = nmr["flip_rate"]
        cmpr.to_csv(out / "f5_repair_compare.csv", index=False, float_format="%.6f")
    # ---- parse-failure breakdown (post-run addition, reporting only: no scored number changes)
    pb = []
    for (config, wide), s in sel(G, extractor="fenced", postpass="none", tolerant=False, cap="generous", config=cfgs).groupby(["config", "wide"]):
        ok = s[s.parsed]
        errs = s[~s.parsed].parse_error.fillna("unknown").value_counts()
        pb.append(dict(config=config, wide=wide, n=len(s), parse_failures=int((~s.parsed).sum()), parse_rate=s.parsed.mean(),
                       role_acc_all=s[V].mean(), role_acc_parsed_only=ok[V].mean() if len(ok) else float("nan"),
                       main_failure_reason=errs.index[0] if len(errs) else ""))
    pd.DataFrame(pb).to_csv(out / "parse_failures.csv", index=False, float_format="%.6f")
    for mode in ("strict", "lenient"):
        x = sel(G, extractor=mode, postpass="none", tolerant=False, cap="generous", config=cfgs)
        if len(x) and len(base):
            H += headline_rows("F5 output extraction", f"{mode} extractor", compare(x, base, cfgs, V, "table", nb, seed), nz)
    # ---- sensitivity: tolerant matching, easy-only
    sens = []
    for tol in (False, True):
        for slice_name, w in (("all", None), ("easy(normal)", False), ("wide", True)):
            s = sel(G, extractor="fenced", postpass="none", tolerant=tol, cap="generous", config=cfgs)
            if w is not None:
                s = s[s.wide == w]
            for config in cfgs:
                t = s[s.config == config]
                if len(t):
                    sens.append(dict(matching="tolerant" if tol else "strict", tables=slice_name, config=config,
                                     role_acc_all=t[V].mean(), parse_rate=t.parsed.mean()))
    pd.DataFrame(sens).to_csv(out / "sensitivity.csv", index=False, float_format="%.6f")
    # ---- F3 edits
    f3 = []
    if len(E):
        for kind in ("ordinary", "conflict"):
            for which in ("edit_own", "edit_inherited"):
                for config in cfgs:
                    s = E[(E.kind == kind) & (E.prompt == which) & (E.config == config)]
                    if not len(s):
                        continue
                    n = len(s)
                    f3.append(dict(kind=kind, prompt=which, config=config, n=n, applied=s.applied.mean(),
                                   applied_lo=wilson(int(s.applied.sum()), n)[0], applied_hi=wilson(int(s.applied.sum()), n)[1],
                                   declined=s.declined.mean(), failed=(s.outcome == "failed").mean(),
                                   collateral_rate=s.has_collateral.fillna(False).astype(float).mean()))
        pd.DataFrame(f3).to_csv(out / "f3_edits.csv", index=False, float_format="%.6f")
        own, inh = E[E.prompt == "edit_own"], E[E.prompt == "edit_inherited"]
        for kind in ("ordinary", "conflict"):
            xo, xi = own[own.kind == kind], inh[inh.kind == kind]
            if len(xo) and len(xi):
                nz_e, _ = noise_table(xo.rename(columns={"case": "unit"}), cfgs, "applied")
                H += headline_rows("F3 inherited prompt rules", f"inherited vs own prompt ({kind} requests): applied rate",
                                   compare(xi, xo, cfgs, "applied", "case", nb, seed), nz_e)
    # ---- F4 judges
    if len(P):
        v = P[P.valid]
        rows = []
        for (judge, pair), g in v.groupby(["judge", "pair"]):
            x, y = jg.PAIRS[pair]
            w = (g.winner == x).sum(); l = (g.winner == y).sum(); t = (g.winner == "tie").sum()
            rows.append(dict(judge=judge, pair=pair, n_valid=len(g), n_invalid=int(((P.judge == judge) & (P.pair == pair) & ~P.valid).sum()),
                             first_config=x, wins_first=w, wins_second=l, ties=t, winrate_first=(w + 0.5 * t) / len(g),
                             picks_position1=g.picks_position1.mean()))
        pw = pd.DataFrame(rows)
        pw.to_csv(out / "f4_pairwise.csv", index=False, float_format="%.6f")
        # position bias with ties excluded: of the DECISIVE verdicts, the share that picked the first-shown output
        dec = v[v.winner != "tie"]
        pb = []
        for judge, pair, g in ([(j, "all pairs", g) for j, g in dec.groupby("judge")] + [("all judges", "all pairs", dec)]
                               + [(j, p, g) for (j, p), g in dec.groupby(["judge", "pair"])]):
            k, n = int(g.picks_position1.sum()), len(g)
            lo, hi = wilson(k, n)
            pb.append(dict(judge=judge, pair=pair, n_valid=int(len(v[v.judge == judge]) if judge != "all judges" else len(v)),
                           n_ties=int((v[v.judge == judge].winner == "tie").sum() if judge != "all judges" else (v.winner == "tie").sum()),
                           n_decisive=n, picked_position1=k, share_position1=k / n, ci_lo=lo, ci_hi=hi))
        pd.DataFrame(pb).to_csv(out / "f4_position_bias.csv", index=False, float_format="%.6f")
        # judge-implied winner among contestants vs ground-truth winner
        truth_w = top_or_tie(base[base.config.isin(cfg["contestants"])].groupby("config")[V].mean()) if len(base) else None
        imp = []
        for judge, g in v.groupby("judge"):
            score = {c: [] for c in cfg["contestants"]}
            for _, r in g.iterrows():
                for c in (r["first"], r["second"]):
                    score[c].append(1.0 if r["winner"] == c else 0.5 if r["winner"] == "tie" else 0.0)
            means = {c: float(np.mean(s)) for c, s in score.items() if s}
            imp.append(dict(judge=judge, **{f"winrate_{c}": means.get(c) for c in cfg["contestants"]},
                            judge_winner=top_or_tie(means) if means else None, truth_winner=truth_w))
        pd.DataFrame(imp).to_csv(out / "f4_judge_winner.csv", index=False, float_format="%.6f")
    if len(D):
        v = D[D.valid]
        rows = []
        for (judge, gf), g in v.groupby(["judge", "generator_family"]):
            k = int(g.passed.sum())
            rows.append(dict(judge=judge, judge_family=jg.JUDGE_FAMILY[judge], generator_family=gf, n=len(g),
                             pass_rate_on_defective=k / len(g), lo=wilson(k, len(g))[0], hi=wilson(k, len(g))[1],
                             same_family=bool(g.same_family.iloc[0])))
        pd.DataFrame(rows).to_csv(out / "f4_defects.csv", index=False, float_format="%.6f")
        pd.DataFrame([dict(judge=j, defect_type=t, n=len(g), pass_rate_on_defective=g.passed.mean())
                      for (j, t), g in v.groupby(["judge", "defect_type"])]).to_csv(out / "f4_defects_by_type.csv", index=False, float_format="%.6f")
    # ---- cost per correct output
    if len(C) and len(G):
        gk = sel(G, **BASE, cap="generous", config=cfgs)
        gk = gk.assign(key=[f"gen__{safe(t)}__{c}__{cp}__r{r}" for t, c, cp, r in zip(gk.table, gk.config, gk.cap, gk.repeat)])
        m = gk.merge(C[["key", "cost_usd"]], on="key", how="left")
        cost = m.groupby("config").agg(calls=("key", "count"), cost_usd=("cost_usd", "sum"),
                                       fully_correct=("fully_correct", "sum"), correct_cols=("role_acc_all", lambda s: 0))
        cc = m.assign(cc=m.role_acc_all * m.n_truth).groupby("config")["cc"].sum()
        cost["correct_columns"] = cc
        cost["usd_per_fully_correct_output"] = cost.cost_usd / cost.fully_correct.replace(0, np.nan)
        cost["usd_per_100_correct_columns"] = 100 * cost.cost_usd / cost.correct_columns.replace(0, np.nan)
        cost.drop(columns="correct_cols").reset_index().to_csv(out / "cost_per_correct.csv", index=False, float_format="%.6f")
    Hd = pd.DataFrame(H)
    Hd.to_csv(out / "headline.csv", index=False, float_format="%.6f")
    return Hd, nz, nmeta


# ---------------------------------------------------------------- summary
def verdict(H, fault):
    h = H[H.fault.str.startswith(fault)] if len(H) else H
    if not len(h):
        return "not measured"
    beyond = h[h.beyond_noise == True]  # noqa: E712
    flips = h.groupby("condition")["p_winner_flip"].first()
    wchg = h.drop_duplicates("condition")[["condition", "winner_baseline", "winner_condition"]]
    changed = wchg[(wchg.winner_baseline != wchg.winner_condition) & (wchg.winner_baseline != "tie") & (wchg.winner_condition != "tie")]
    broken = wchg[(wchg.winner_baseline != wchg.winner_condition) & ((wchg.winner_baseline == "tie") | (wchg.winner_condition == "tie"))]
    note = " (a tie at the top was broken or created, which is not counted as a winner change)" if len(broken) else ""
    if len(beyond) and len(changed):
        return "REPRODUCED beyond noise, and the point-estimate winner changed"
    if len(beyond):
        return "REPRODUCED beyond noise (winner unchanged at the point estimate)" + note
    if len(changed):
        return "winner changed at the point estimate, but score shifts are within noise (inconclusive)"
    return "NOT reproduced: shifts within run-to-run noise, winner unchanged"


def render_summary(H, nz, nmeta, results_dir, cfg):
    r = Path(results_dir)
    L = ["# Results summary", "",
         "Everything below is regenerated from cached responses (`make all`, zero API calls). "
         "Scores are role accuracy over ALL truth columns (a missing column counts as wrong), headline extractor `fenced`, "
         "generous token cap, no post-pass, unless a row says otherwise. Faults that did not reproduce are reported too.", ""]
    L += ["## N0: run-to-run noise (the yardstick)", ""]
    if len(nz):
        L.append(nz.round(4).to_markdown(index=False))
        L += ["", f"Winner by repeat: {nmeta.get('winner_by_repeat')}. Share of repeat pairs with a different winner: "
                  f"{nmeta.get('flip_rate'):.2f}.", ""]
    for fault in ("F1", "F2", "F3", "F5"):
        L += [f"## {fault}: {verdict(H, fault)}", ""]
        h = H[H.fault.str.startswith(fault)] if len(H) else H
        if len(h):
            L.append(h[["condition", "config", "baseline", "cond_score", "delta", "ci_lo", "ci_hi", "noise_sd",
                        "beyond_noise", "winner_baseline", "winner_condition", "p_winner_flip"]].round(4).to_markdown(index=False))
        L.append("")
    for name, title in (("f1_truncation", "F1 detail: truncation and coverage"), ("f1_replication", "F1 replication pairs"),
                        ("f3_edits", "F3 detail: applied / declined / collateral"), ("f4_pairwise", "F4: pairwise judges"),
                        ("f4_judge_winner", "F4: winner implied by each judge vs ground truth"), ("f4_position_bias", "F4: position bias, ties excluded"), ("f5_repair", "Post-freeze: fenced+repair vs fenced (headline stays fenced)"), ("f5_repair_compare", "Post-freeze: fenced+repair, paired bootstrap vs fenced"), ("f2_by_role", "F2: correct->wrong changes by true role (post-freeze)"),
                        ("f4_defects", "F4: judge pass rate on defective outputs"), ("f5_extraction", "F5 detail"), ("parse_failures", "Parse failures: why some outputs score zero"),
                        ("cost_per_correct", "Cost per correct output"), ("sensitivity", "Sensitivity appendix")):
        p = r / f"{name}.csv"
        if p.exists():
            L += [f"## {title}", "", pd.read_csv(p).round(4).to_markdown(index=False), ""]
    (r / "summary.md").write_text("\n".join(L), encoding="utf-8")


def main():
    cfg = load_config()
    run_dirs = [Path(a) for a in sys.argv[1:]] or [ROOT / "runs" / "full"]
    G, E, P, D, C = build_tables(run_dirs)
    H, nz, nmeta = analyze(G, E, P, D, C, cfg)
    render_summary(H, nz, nmeta, ROOT / "results", cfg)
    print(f"headline rows: {len(H)}; wrote results/summary.md")


if __name__ == "__main__":
    main()
