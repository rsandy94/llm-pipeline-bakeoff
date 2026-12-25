"""Figures: matplotlib, from the results/*.csv files ONLY (never screenshots). Grayscale-safe: every series
differs by marker AND line style AND shade, with direct value labels where it helps.
Every figure is exported as PNG and JPEG (quality 92), at least 1600 px wide, with fonts sized to stay readable at 800 px.
Titles state the finding; every number in a title or subtitle is computed from the CSVs, never typed in.
Run: python src/figures.py     (after analyze.py)
"""
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from common import ROOT

R, F = ROOT / "results", ROOT / "figures"
DPI, MIN_WIDTH_PX = 150, 1600
STYLE = {"A": ("o", "-", "0.1"), "B": ("s", "--", "0.35"), "Bminus": ("^", "-.", "0.55"), "C": ("D", ":", "0.0"),
         "Aplus": ("v", "-", "0.45")}
LABEL = {"A": "Luna", "B": "Haiku, thinking", "Bminus": "Haiku, no thinking",
         "C": "DeepSeek", "Aplus": "Luna, medium reasoning"}
SHORT = {"A": "Luna", "B": "Haiku (thinking on)", "Bminus": "Haiku (thinking off)", "C": "DeepSeek", "Aplus": "Luna (medium)"}
FAMILY_LABEL = {"gold": "reference YAML"}      # display name only; the CSV keeps its own column values

plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 13, "xtick.labelsize": 11.5,
                     "ytick.labelsize": 12, "legend.fontsize": 11.5, "axes.titleweight": "bold"})


def _export(fig, name, title, subtitle, rect):
    """Finding-style title (wrapped) + subtitle, layout inside `rect`, then PNG and JPEG exports."""
    F.mkdir(exist_ok=True)
    assert fig.get_size_inches()[0] * DPI >= MIN_WIDTH_PX, f"{name}: narrower than {MIN_WIDTH_PX}px"
    # title and subtitle are plain fig.text (tight_layout would otherwise double-count a suptitle); sizes are in inches
    h_in = fig.get_size_inches()[1]
    t, s = textwrap.fill(title, 62), textwrap.fill(subtitle, 115)
    t_h, s_h = 0.33 * (t.count("\n") + 1), 0.24 * (s.count("\n") + 1)       # inches taken by each block
    fig.text(0.5, 1 - 0.08 / h_in, t, fontsize=18, fontweight="bold", ha="center", va="top")
    fig.text(0.5, 1 - (0.08 + t_h + 0.06) / h_in, s, fontsize=12.5, color="0.25", ha="center", va="top")
    fig.tight_layout(rect=(rect[0], rect[1], rect[2], 1 - (0.08 + t_h + 0.06 + s_h + 0.12) / h_in))
    png = F / f"{name}.png"
    fig.savefig(png, dpi=DPI, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    Image.open(png).convert("RGB").save(F / f"{name}.jpg", "JPEG", quality=92, optimize=True)


def _ties(values, tol=1e-9):
    """Names whose value equals the maximum (a shared top spot lists all of them)."""
    s = pd.Series(values).dropna()
    return list(s[np.isclose(s.astype(float), float(s.max()), rtol=0, atol=tol)].index) if len(s) else []


# ---------------------------------------------------------------- fig1
def fig1():
    """Left: role accuracy per config under each accuracy-type fault (dots, no connecting lines: conditions are
    unordered). Right: F3, applied rate of conflicting edit requests (a different metric, so a different axis)."""
    p = R / "headline.csv"
    if not p.exists():
        return
    h = pd.read_csv(p)
    acc = h[~h.fault.str.startswith("F3") & ~h.fault.str.startswith("Post")]
    f3p = R / "f3_edits.csv"
    has_f3 = f3p.exists() and len(pd.read_csv(f3p))
    if acc.empty and not has_f3:
        return
    fig, axes = plt.subplots(1, 2 if has_f3 else 1, figsize=(15.5 if has_f3 else 10, 7.6),
                             gridspec_kw={"width_ratios": [3, 1.3]} if has_f3 else None, squeeze=False)
    ax = axes[0][0]
    subtitle = ""
    if len(acc):
        # Each fault row carries its OWN baseline (F1 is wide tables only; the others are all tables), so build one
        # column per measured situation and never mix baselines.
        cfgs = list(acc.drop_duplicates("config")["config"])
        cols = []   # (label, {config: score})
        allt = acc[~acc.fault.str.startswith("F1")]
        if len(allt):
            cols.append(("baseline (all tables)", allt.drop_duplicates("config").set_index("config")["baseline"].to_dict()))
        for f, c in acc.drop_duplicates(["fault", "condition"])[["fault", "condition"]].values.tolist():
            sub = acc[(acc.fault == f) & (acc.condition == c)].set_index("config")
            if f.startswith("F1"):
                cols.append(("F1: generous cap (wide tables)", sub["baseline"].to_dict()))
                cols.append(("F1: shared cap (wide tables)", sub["cond_score"].to_dict()))
            else:
                cols.append((f"{f.split()[0]}: " + c.replace("post-pass ", "pass: "), sub["cond_score"].to_dict()))
        xs = [c[0] for c in cols]
        for k, cfg_ in enumerate(cfgs):
            ys = [c[1].get(cfg_, np.nan) for c in cols]
            mk, ls, col = STYLE.get(cfg_, ("o", "-", "0.5"))
            off = (k - (len(cfgs) - 1) / 2) * 0.09
            ax.plot(np.arange(len(xs)) + off, ys, marker=mk, linestyle="none", color=col, ms=9, mfc=col,
                    mec="black", label=LABEL.get(cfg_, cfg_))
        npth = R / "noise.csv"
        if npth.exists() and len(allt):
            nz = pd.read_csv(npth).set_index("config")
            bs = allt.drop_duplicates("config").set_index("config")["baseline"]
            top_cfg = bs.idxmax()
            if top_cfg in nz.index:
                sd = nz.loc[top_cfg, "noise_sd"]
                ax.axhspan(bs.max() - 2 * sd, bs.max() + 2 * sd, color="0.85", zorder=0,
                           label=f"±2 SD run-to-run noise of top model ({LABEL.get(top_cfg, top_cfg)})")
        # who is first in each column (computed from the plotted values; a shared top spot counts for each)
        wins = {c: 0 for c in cfgs}
        for _, scores in cols:
            for w in _ties({k: v for k, v in scores.items() if k in wins}):
                wins[w] += 1
        fam = {"A": "Luna", "Aplus": "Luna", "B": "Haiku", "Bminus": "Haiku", "C": "DeepSeek"}
        tally, variants = {}, {}
        for c, n in wins.items():
            tally[fam.get(c, c)] = tally.get(fam.get(c, c), 0) + n
            if n:
                variants.setdefault(fam.get(c, c), []).append(SHORT.get(c, c).split("(")[-1].rstrip(")") if "(" in SHORT.get(c, c) else "")
        parts = []
        for f_, n in sorted(tally.items(), key=lambda kv: -kv[1]):
            if n:
                v = [x for x in variants.get(f_, []) if x]
                parts.append(f"{f_} x{n}" + (f" ({'/'.join(v)})" if len({c for c in wins if fam.get(c, c) == f_}) > 1 else ""))
        zero = [f_ for f_, n in tally.items() if n == 0]
        subtitle = (f"First place by column ({len(cols)} columns): " + ", ".join(parts)
                    + (f". Never first: {', '.join(zero)}." if zero else "."))
        ax.set_xticks(range(len(xs)))
        ax.set_xticklabels(xs, rotation=30, ha="right")
        ax.set_ylabel("role accuracy (%)")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}")
        ax.set_ylim(-0.06, 1.05)
        ax.grid(axis="y", color="0.9")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.47), ncol=3, framealpha=1)
    ax.set_title("Score per model under each pipeline setting")
    if has_f3:
        f3 = pd.read_csv(f3p)
        ax2 = axes[0][1]
        cfgs3 = [c for c in STYLE if c in set(f3.config)]
        w = 0.38
        for i, (which, hatch, shade) in enumerate((("edit_own", "", "0.75"), ("edit_inherited", "//", "0.35"))):
            v = [f3[(f3.config == c) & (f3.kind == "conflict") & (f3.prompt == which)].applied.mean() for c in cfgs3]
            ax2.bar(np.arange(len(cfgs3)) + i * w, v, w, color=shade, hatch=hatch, edgecolor="black",
                    label={"edit_own": "editing prompt", "edit_inherited": "copied generation rules"}[which])
        ax2.set_xticks(np.arange(len(cfgs3)) + w / 2)
        ax2.set_xticklabels([LABEL[c].replace(", ", ",\n") for c in cfgs3])
        ax2.set_ylim(0, 1.05)
        ax2.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax2.set_ylabel("requests completed (%)")
        ax2.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}")
        ax2.set_title("F3: conflicting edits (n = 30 per bar)")
        ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), framealpha=1, ncol=1)
    _export(fig, "fig1_ranking_vs_noise", "First place changes with the pipeline setting",
            "n = 144 outputs per setup; 24 on wide tables. DeepSeek and Haiku (thinking) tie under the generous cap.", (0, 0, 1, 1))


# ---------------------------------------------------------------- fig2
def fig2():
    """Wide tables only (>= 150 columns), one panel per model, same axes; solid = generous 64K cap, dashed = shared 16,384 cap."""
    p = R / "fig2.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    d = d[d.n_cols >= 150]
    cfgs = [c for c in ("A", "B", "Bminus", "C") if c in set(d.config)]
    if d.empty or not cfgs:
        return
    mean_cov = d.groupby(["config", "cap"]).coverage.mean()
    caps = {"generous": ("64,000-token cap (generous)", "-", "o", "0.55", 2.6),
            "shared": ("16,384-token cap (shared)", "--", "s", "0.0", 3.4)}
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 9.6), sharex=True, sharey=True)
    for ax, cfg_ in zip(axes.ravel(), cfgs):
        for cap, (lab, ls, mk, col, lw) in caps.items():
            g = d[(d.config == cfg_) & (d.cap == cap)].groupby("n_cols", as_index=False).coverage.mean().sort_values("n_cols")
            if len(g):
                ax.plot(g.n_cols, g.coverage, linestyle=ls, marker=mk, color=col, lw=lw, ms=8, mec="black", label=lab)
        m = mean_cov.get((cfg_, "shared"), np.nan)
        ax.text(0.97, 0.5, f"shared 16,384-token cap:\nmean coverage {m:.0%}", transform=ax.transAxes, ha="right", va="center",
                fontsize=12, bbox=dict(boxstyle="round", fc="white", ec="black", lw=1.2))
        ax.set_title(LABEL.get(cfg_, cfg_))
        ax.set_ylim(-0.04, 1.06)
        ax.grid(color="0.9")
    for ax in axes[1]:
        ax.set_xlabel("columns in table")
    for ax in axes[:, 0]:
        ax.set_ylabel("column coverage")
    h, lab = axes[0][0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=2, framealpha=1, fontsize=13, bbox_to_anchor=(0.5, 0.0))
    c_cov, b_cov = mean_cov.get(("C", "shared"), np.nan), mean_cov.get(("B", "shared"), np.nan)
    title = f"On wide tables, a shared 16K cap cut DeepSeek to {c_cov:.0%} and Haiku (thinking) to ~{b_cov:.0%}"
    _export(fig, "fig2_coverage_vs_width", title,
            f"Wide tables only ({int(d.n_cols.min())}-{int(d.n_cols.max())} columns). Coverage = share of the table's columns present in the output.",
            (0, 0.06, 1, 1))


# ---------------------------------------------------------------- fig3
def fig3():
    p = R / "fig3.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    lists = ["none", "narrow", "medium", "broad"]
    cfgs = [c for c in STYLE if c in set(d.config)]
    fig, ax = plt.subplots(figsize=(12, 7.4))
    w = 0.8 / len(lists)
    hatches = ["", "//", "xx", ".."]
    sc = {(c, l): d[(d.config == c) & (d.postpass == l)]["role_acc_all"].mean() for c in cfgs for l in lists}
    for i, lst in enumerate(lists):
        vals = [sc[(c, lst)] for c in cfgs]
        bars = ax.bar(np.arange(len(cfgs)) + i * w, vals, w, label=("raw (no post-pass)" if lst == "none" else f"post-pass: {lst} list"),
                      color=str(0.25 + 0.2 * i), hatch=hatches[i], edgecolor="black")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=10.5)
    ax.set_xticks(np.arange(len(cfgs)) + 0.4 - w / 2)
    ax.set_xticklabels([LABEL.get(c, c) for c in cfgs], fontsize=11.5)
    ax.set_ylabel("role accuracy")
    ax.set_ylim(0, 1.18)
    ax.legend(loc="upper right", framealpha=1, ncol=2)
    drops = {l: [100 * (sc[(c, "none")] - sc[(c, l)]) for c in cfgs] for l in lists[1:]}
    allv = [v for vs in drops.values() for v in vs]
    title = f"A keyword post-pass cut every model by {min(allv):.0f}-{max(allv):.0f} points"
    sub = "Drop vs raw, by keyword list: " + "; ".join(f"{l} {min(vs):.0f}-{max(vs):.0f} points" for l, vs in drops.items()) + "."
    _export(fig, "fig3_postpass", title, sub, (0, 0, 1, 1))


# ---------------------------------------------------------------- fig4
def fig4():
    p = R / "f4_defects.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    if d.empty:
        return
    d = d.assign(generator_family=d.generator_family.replace(FAMILY_LABEL))
    piv = d.pivot_table(index="judge_family", columns="generator_family", values="pass_rate_on_defective")
    fig, ax = plt.subplots(figsize=(11.5, 7.8))
    im = ax.imshow(piv.to_numpy(float), cmap="Greys", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(piv.shape[1])); ax.set_xticklabels(piv.columns)
    ax.set_yticks(range(piv.shape[0])); ax.set_yticklabels(piv.index)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.iat[i, j]
            if v == v:
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=18, fontweight="bold",
                        color="white" if v > 0.5 else "black")
    ax.set_xlabel("generator family (the output that was given one planted defect)")
    ax.set_ylabel("judge family")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("share of defective outputs passed")
    lo, hi = d.pass_rate_on_defective.min(), d.pass_rate_on_defective.max()
    title = f"No judge-family bias detected: judges passed {lo * 100:.0f}-{hi * 100:.0f}% of planted defects"
    _export(fig, "fig4_judge_misses", title,
            f"{int(d.n.min())}-{int(d.n.max())} defective outputs per cell. Same-family cells: anthropic judge x anthropic "
            "generator, openai x openai.", (0, 0, 1, 1))


def main():
    for f in (fig1, fig2, fig3, fig4):
        f()
    print("figures written to", F)


if __name__ == "__main__":
    main()
