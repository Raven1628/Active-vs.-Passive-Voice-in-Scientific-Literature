import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))
df = df.dropna(subset=["cites_norm", "active_ratio"]).copy()

PUB_ORDER = ("Wiley", "Elsevier", "Nature / Springer", "Oxford University Press", "MDPI", "Taylor & Francis")
PALETTE = {
    "Wiley": "#1f77b4",
    "Elsevier": "#ff7f0e",
    "Nature / Springer": "#2ca02c",
    "Oxford University Press": "#d62728",
    "MDPI": "#9467bd",
    "Taylor & Francis": "#8c564b",
}
X_TICKS = (0.3, 0.5, 0.7, 0.9)

def p_stars(p):
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "n.s."

def fmt_p(p):
    return f"{p:.3g}" if p >= 0.001 else f"{p:.2e}"

pubs = [p for p in PUB_ORDER if p in df["publisher"].unique()]
ncols = 3
nrows = int(np.ceil(len(pubs) / ncols))
ratios = (1.15,) + (1.0,) * nrows
y_max = max(float(np.ceil(np.percentile(df["cites_norm"], 97) * 1.15 * 2) / 2), 2.0)

fig = plt.figure(figsize=(15, 4.4 + 3.2 * nrows), dpi=300)
gs = gridspec.GridSpec(nrows + 1, ncols, height_ratios=ratios, hspace=0.45, wspace=0.28)
fig.suptitle("Figure 3. JIF-normalized citation rate vs. active voice across publishers", fontsize=15, fontweight="bold", y=0.98)

ax_top = fig.add_subplot(gs[0, :])
ax_top.text(-0.06, 1.08, "(a)", transform=ax_top.transAxes, fontsize=13, fontweight="bold", va="top")
ax_top.set_title("Overall JIF-normalized citations (citations/year ÷ JIF) vs. active voice", loc="left", fontsize=11.5, fontweight="bold", pad=10)

res_all = stats.linregress(df["active_ratio"], df["cites_norm"])
x_grid = np.linspace(0.25, 0.98, 200)
y_hat = res_all.intercept + res_all.slope * x_grid

n_all = len(df)
xm = df["active_ratio"].mean()
sxx = np.sum((df["active_ratio"] - xm) ** 2)
dof = n_all - 2
s_err = np.sqrt(np.sum((df["cites_norm"] - (res_all.intercept + res_all.slope * df["active_ratio"])) ** 2) / dof)
ci = stats.t.ppf(0.975, dof) * s_err * np.sqrt(1.0 / n_all + (x_grid - xm) ** 2 / sxx)

ax_top.scatter(df["active_ratio"], df["cites_norm"], color="#555555", alpha=0.12, s=12, edgecolors="none", zorder=1)
ax_top.fill_between(x_grid, y_hat - ci, y_hat + ci, color="black", alpha=0.14, zorder=2)
ax_top.plot(x_grid, y_hat, color="black", linewidth=2.0, zorder=3)

df["bin"] = pd.qcut(df["active_ratio"], q=10, duplicates="drop")
binned = df.groupby("bin", observed=True).agg(xm=("active_ratio", "mean"), ym=("cites_norm", "mean"), sem=("cites_norm", "sem"))
ax_top.errorbar(binned["xm"], binned["ym"], yerr=1.96 * binned["sem"], fmt="o", color="#d62728", markersize=5.5, elinewidth=1.4, capsize=3, zorder=4)

ax_top.text(
    0.02, 0.93,
    f"OLS slope: b = {res_all.slope:+.4f} (SE = {res_all.stderr:.4f})\nR² = {res_all.rvalue**2:.3f}, p = {fmt_p(res_all.pvalue)} {p_stars(res_all.pvalue)}\nn = {len(df)} papers ({df['journal'].nunique()} journals)",
    transform=ax_top.transAxes, fontsize=9, family="monospace", va="top", ha="left",
    bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="black", alpha=0.92), zorder=10
)

ax_top.set_xlim(0.25, 1.0)
ax_top.set_xticks(X_TICKS)
ax_top.set_ylim(0.0, y_max)
ax_top.set_ylabel("Citations/year ÷ JIF", fontsize=10.5)
ax_top.set_xlabel("Active voice proportion", fontsize=10.5)
ax_top.spines["top"].set_visible(False)
ax_top.spines["right"].set_visible(False)

for idx, pub in enumerate(pubs):
    r, c = 1 + (idx // ncols), idx % ncols
    ax = fig.add_subplot(gs[r, c])
    if idx == 0:
        ax.text(-0.22, 1.18, "(b)", transform=ax.transAxes, fontsize=13, fontweight="bold", va="top")

    sub = df[df["publisher"] == pub].copy()
    color = PALETTE.get(pub, "#1f77b4")
    res = stats.linregress(sub["active_ratio"], sub["cites_norm"])

    sub_x = np.linspace(0.25, 0.98, 120)
    sub_y = res.intercept + res.slope * sub_x
    n_s = len(sub)
    xm_s = sub["active_ratio"].mean()
    sxx_s = np.sum((sub["active_ratio"] - xm_s) ** 2)
    dof_s = max(n_s - 2, 1)
    se_s = np.sqrt(np.sum((sub["cites_norm"] - (res.intercept + res.slope * sub["active_ratio"])) ** 2) / dof_s)
    ci_s = stats.t.ppf(0.975, dof_s) * se_s * np.sqrt(1.0 / n_s + (sub_x - xm_s) ** 2 / max(sxx_s, 1e-9))

    ax.scatter(sub["active_ratio"], sub["cites_norm"], color=color, alpha=0.14, s=10, edgecolors="none", zorder=1)
    ax.fill_between(sub_x, np.clip(sub_y - ci_s, 0, y_max), np.clip(sub_y + ci_s, 0, y_max), color=color, alpha=0.18, zorder=2)
    ax.plot(sub_x, sub_y, color=color, linewidth=1.8, zorder=3)

    sub["qbin"] = pd.qcut(sub["active_ratio"], q=5, duplicates="drop")
    q_agg = sub.groupby("qbin", observed=True).agg(xm=("active_ratio", "mean"), ym=("cites_norm", "mean"), sem=("cites_norm", "sem"))
    ax.errorbar(q_agg["xm"], q_agg["ym"], yerr=1.96 * q_agg["sem"], fmt="o", color=color, markersize=4, capsize=2.5, zorder=4)

    ax.set_title(f"{pub} (n={len(sub)})", fontsize=10, fontweight="bold", color=color, pad=6)
    ax.set_xlim(0.25, 1.0)
    ax.set_xticks(X_TICKS)
    ax.set_ylim(0.0, y_max)
    ax.tick_params(labelsize=8.5)
    ax.set_ylabel("Cites/yr ÷ JIF", fontsize=9)
    ax.set_xlabel("Active voice", fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(
        0.96, 0.92, f"b = {res.slope:+.4f}\np = {fmt_p(res.pvalue)} {p_stars(res.pvalue)}",
        transform=ax.transAxes, fontsize=8, family="monospace", va="top", ha="right",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="gray", alpha=0.92),
        zorder=10, clip_on=False
    )

for empty_idx in range(len(pubs), nrows * ncols):
    fig.add_subplot(gs[1 + (empty_idx // ncols), empty_idx % ncols]).axis("off")

out = os.path.join(BASE, "figures", "fig3_jif_normalized_citations.png")
plt.savefig(out, dpi=300, bbox_inches="tight")
print(f"Wrote {out}")
