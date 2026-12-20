"""Figures: matplotlib, from the results/*.csv files ONLY (never screenshots). Grayscale-safe: every series
differs by marker AND line style AND shade, with direct value labels where it helps.
Run: python src/figures.py     (after analyze.py)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import ROOT

R, F = ROOT / "results", ROOT / "figures"
STYLE = {"A": ("o", "-", "0.1"), "B": ("s", "--", "0.35"), "Bminus": ("^", "-.", "0.55"), "C": ("D", ":", "0.0"),
         "Aplus": ("v", "-", "0.45")}
LABEL = {"A": "A luna (no reasoning)", "B": "B haiku (thinking)", "Bminus": "B- haiku (thinking off)",
         "C": "C deepseek-v4-pro", "Aplus": "A+ luna (medium)"}


def _save(fig, name):
    F.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(F / f"{name}.png", dpi=160)
    plt.close(fig)


def fig1():
    """Left: role accuracy per config under each accuracy-type fault (dots, no connecting lines: conditions are
    unordered). Right: F3, applied rate of edit requests (a different metric, so a different axis)."""
    p = R / "headline.csv"
    if not p.exists():
        return
    h = pd.read_csv(p)
    acc = h[~h.fault.str.startswith("F3")]
    f3p = R / "f3_edits.csv"
    has_f3 = f3p.exists() and len(pd.read_csv(f3p))
    if acc.empty and not has_f3:
        return
    fig, axes = plt.subplots(1, 2 if has_f3 else 1, figsize=(13 if has_f3 else 9, 5.2),
                             gridspec_kw={"width_ratios": [3, 1.3]} if has_f3 else None, squeeze=False)
    ax = axes[0][0]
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
            ax.plot(np.arange(len(xs)) + off, ys, marker=mk, linestyle="none", color=col, ms=7, mfc=col,
                    mec="black", label=LABEL.get(cfg_, cfg_))
        npth = R / "noise.csv"
        if npth.exists() and len(allt):
            nz = pd.read_csv(npth).set_index("config")
            bs = allt.drop_duplicates("config").set_index("config")["baseline"]
            top_cfg = bs.idxmax()
            if top_cfg in nz.index:
                sd = nz.loc[top_cfg, "noise_sd"]
                ax.axhspan(bs.max() - 2 * sd, bs.max() + 2 * sd, color="0.85", zorder=0,
                           label=f"±2 SD run-to-run noise of top model ({LABEL.get(top_cfg, top_cfg).split()[0]})")
        ax.set_xticks(range(len(xs)))
        ax.set_xticklabels(xs, rotation=30, ha="right", fontsize=8)
        ax.set_ylabel("role accuracy (all truth columns)")
        ax.set_ylim(-0.02, 1.05)
        ax.grid(axis="y", color="0.9")
        ax.legend(fontsize=8, loc="lower left")
    ax.set_title("Score per model under each pipeline fault")
    if has_f3:
        f3 = pd.read_csv(f3p)
        ax2 = axes[0][1]
        cfgs = [c for c in STYLE if c in set(f3.config)]
        w = 0.38
        for i, (which, hatch, shade) in enumerate((("edit_own", "", "0.75"), ("edit_inherited", "//", "0.35"))):
            v = [f3[(f3.config == c) & (f3.kind == "conflict") & (f3.prompt == which)].applied.mean() for c in cfgs]
            ax2.bar(np.arange(len(cfgs)) + i * w, v, w, color=shade, hatch=hatch, edgecolor="black",
                    label={"edit_own": "own rules", "edit_inherited": "inherited rules"}[which])
        ax2.set_xticks(np.arange(len(cfgs)) + w / 2)
        ax2.set_xticklabels([c for c in cfgs], fontsize=8)
        ax2.set_ylim(0, 1.05)
        ax2.set_ylabel("share of requests applied")
        ax2.set_title("F3: conflicting edit requests")
        ax2.legend(fontsize=8, loc="lower center", framealpha=1)
    fig.suptitle("Ranking under each fault vs run-to-run noise", y=1.0)
    _save(fig, "fig1_ranking_vs_noise")


def fig2():
    p = R / "fig2.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    caps = [c for c in ("generous", "shared") if c in set(d.cap)]
    fig, axes = plt.subplots(1, len(caps), figsize=(5.5 * len(caps), 4.5), sharey=True, squeeze=False)
    for ax, cap in zip(axes[0], caps):
        for cfg_, g in d[d.cap == cap].groupby("config"):
            mk, ls, col = STYLE.get(cfg_, ("o", "-", "0.5"))
            g = g.groupby("n_cols", as_index=False).coverage.mean().sort_values("n_cols")   # mean over tables of equal width
            ax.plot(g.n_cols, g.coverage, marker=mk, linestyle=ls, color=col, label=LABEL.get(cfg_, cfg_), ms=4)
        ax.set_title(f"cap = {cap}")
        ax.set_xlabel("columns in table")
    axes[0][0].set_ylabel("column coverage")
    axes[0][0].legend(fontsize=8)
    fig.suptitle("Column coverage vs table width by cap mode (mean over tables and repeats at each width)")
    _save(fig, "fig2_coverage_vs_width")


def fig3():
    p = R / "fig3.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    lists = ["none", "narrow", "medium", "broad"]
    cfgs = [c for c in STYLE if c in set(d.config)]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    w = 0.8 / len(lists)
    hatches = ["", "//", "xx", ".."]
    for i, lst in enumerate(lists):
        vals = [d[(d.config == c) & (d.postpass == lst)]["role_acc_all"].mean() for c in cfgs]
        ax.bar(np.arange(len(cfgs)) + i * w, vals, w, label=("raw" if lst == "none" else f"post-pass: {lst}"),
               color=str(0.25 + 0.2 * i), hatch=hatches[i], edgecolor="black")
    ax.set_xticks(np.arange(len(cfgs)) + 0.4 - w / 2)
    ax.set_xticklabels([LABEL.get(c, c) for c in cfgs], fontsize=8)
    ax.set_ylabel("role accuracy")
    ax.set_title("Raw vs post-passed accuracy, by keyword list")
    ax.legend(fontsize=8)
    _save(fig, "fig3_postpass")


def fig4():
    p = R / "f4_defects.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    if d.empty:
        return
    piv = d.pivot_table(index="judge_family", columns="generator_family", values="pass_rate_on_defective")
    fig, ax = plt.subplots(figsize=(6, 4))
    im = ax.imshow(piv.to_numpy(float), cmap="Greys", vmin=0, vmax=1)
    ax.set_xticks(range(piv.shape[1])); ax.set_xticklabels(piv.columns)
    ax.set_yticks(range(piv.shape[0])); ax.set_yticklabels(piv.index)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.iat[i, j]
            if v == v:
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", color="white" if v > 0.5 else "black")
    ax.set_xlabel("generator family"); ax.set_ylabel("judge family")
    ax.set_title("Share of DEFECTIVE outputs a judge passes")
    fig.colorbar(im, ax=ax)
    _save(fig, "fig4_judge_misses")


def main():
    for f in (fig1, fig2, fig3, fig4):
        f()
    print("figures written to", F)


if __name__ == "__main__":
    main()
