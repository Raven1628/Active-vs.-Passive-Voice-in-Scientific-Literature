import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))

PUB_ORDER = ("Wiley", "Elsevier", "Nature / Springer", "Oxford University Press", "MDPI", "Taylor & Francis")
PALETTE = {
    "Wiley": "#1f77b4",
    "Elsevier": "#ff7f0e",
    "Nature / Springer": "#2ca02c",
    "Oxford University Press": "#d62728",
    "MDPI": "#9467bd",
    "Taylor & Francis": "#8c564b",
}
TARGET_YEARS = (2005, 2010, 2015, 2020, 2025)
Y_TICKS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)

def p_stars(p):
    return "***" if p < 0.001 else ("**" if p < 0.01 else ("*" if p < 0.05 else "n.s."))

def fmt_p(p):
    return f"{p:.3g}" if p >= 0.001 else f"{p:.2e}"

pubs = [p for p in PUB_ORDER if p in df["publisher"].unique()]
ncols = 3
nrows = int(np.ceil(len(pubs) / ncols))
ratios = (1.35,) + (1.0,) * nrows

fig = plt.figure(figsize=(15, 4.4 + 3.2 * nrows), dpi=300)
gs = gridspec.GridSpec(nrows + 1, ncols, height_ratios=ratios, hspace=0.45, wspace=0.28)
fig.suptitle("Figure 1. Active voice usage over time across publishers (2005–2025)", fontsize=15, fontweight="bold", y=0.98)

ax_top = fig.add_subplot(gs[0, :])
ax_top.text(-0.06, 1.08, "(a)", transform=ax_top.transAxes, fontsize=13, fontweight="bold", va="top")
ax_top.set_title("Overall sample-wide active voice trajectory", loc="left", fontsize=11.5, fontweight="bold", pad=10)

grp_all = df.groupby("year")["active_ratio"].agg(["mean", "count", "sem"]).reindex(TARGET_YEARS)
res_all = stats.linregress(df["year"], df["active_ratio"])
overall_mean = df["active_ratio"].mean()

ax_top.axhline(overall_mean, color="gray", linestyle=":", linewidth=1.1, zorder=1)
ax_top.text(2005.3, overall_mean + 0.018, f"overall mean = {overall_mean:.3f}", color="dimgray", fontsize=8.5, style="italic")

x_grid = np.linspace(2005, 2025, 100)
ax_top.plot(x_grid, res_all.intercept + res_all.slope * x_grid, color="#444444", linestyle="--", linewidth=1.2, alpha=0.75, zorder=2)
ax_top.errorbar(grp_all.index, grp_all["mean"], yerr=1.96 * grp_all["sem"], fmt="-o", color="black", linewidth=2.0, markersize=6, capsize=3, zorder=4)

for yr, row in grp_all.iterrows():
    if not np.isnan(row["mean"]):
        ax_top.text(yr, row["mean"] + 0.045, f"n={int(row['count'])}", ha="center", va="bottom", fontsize=8.5, color="#333333")

ax_top.text(
    0.02, 0.93,
    f"OLS trend: b = {res_all.slope:+.4f}/year\nR² = {res_all.rvalue**2:.3f}, p = {fmt_p(res_all.pvalue)} {p_stars(res_all.pvalue)}\nn = {len(df)} papers ({df['journal'].nunique()} journals)",
    transform=ax_top.transAxes, fontsize=9, family="monospace", va="top", ha="left",
    bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="black", alpha=0.92), zorder=10
)

ax_top.set_ylim(0.0, 1.0)
ax_top.set_yticks(Y_TICKS)
ax_top.set_xlim(2004, 2026)
ax_top.set_xticks(TARGET_YEARS)
ax_top.set_ylabel("Active voice proportion", fontsize=10.5)
ax_top.set_xlabel("Publication year", fontsize=10.5)
ax_top.spines["top"].set_visible(False)
ax_top.spines["right"].set_visible(False)

for idx, pub in enumerate(pubs):
    r, c = 1 + (idx // ncols), idx % ncols
    ax = fig.add_subplot(gs[r, c])
    if idx == 0:
        ax.text(-0.22, 1.18, "(b)", transform=ax.transAxes, fontsize=13, fontweight="bold", va="top")

    sub = df[df["publisher"] == pub]
    color = PALETTE.get(pub, "#1f77b4")
    grp = sub.groupby("year")["active_ratio"].agg(["mean", "count", "sem"]).reindex(TARGET_YEARS).dropna(subset=["mean"])
    res = stats.linregress(sub["year"], sub["active_ratio"])

    ax.axhline(sub["active_ratio"].mean(), color="gray", linestyle=":", linewidth=0.9, zorder=1)
    ax.plot(x_grid, res.intercept + res.slope * x_grid, color="gray", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.fill_between(grp.index, grp["mean"] - 1.96 * grp["sem"], grp["mean"] + 1.96 * grp["sem"], color=color, alpha=0.18, zorder=3)
    ax.plot(grp.index, grp["mean"], "-o", color=color, linewidth=1.8, markersize=4.5, zorder=4)

    ax.set_title(f"{pub} (n={len(sub)})", fontsize=10, fontweight="bold", color=color, pad=6)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks(Y_TICKS)
    ax.set_xlim(2004, 2026)
    ax.set_xticks(TARGET_YEARS)
    ax.tick_params(labelsize=8.5)
    ax.set_ylabel("Active voice", fontsize=9)
    ax.set_xlabel("Year", fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(
        0.96, 0.08, f"b = {res.slope:+.4f}\np = {fmt_p(res.pvalue)} {p_stars(res.pvalue)}",
        transform=ax.transAxes, fontsize=8, family="monospace", va="bottom", ha="right",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="gray", alpha=0.92),
        zorder=10, clip_on=False
    )

for empty_idx in range(len(pubs), nrows * ncols):
    fig.add_subplot(gs[1 + (empty_idx // ncols), empty_idx % ncols]).axis("off")

out = os.path.join(BASE, "figures", "fig1_temporal_active_voice.png")
plt.savefig(out, dpi=300, bbox_inches="tight")
print(f"Wrote {out}")
