import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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

pub_rank = {p: i for i, p in enumerate(PUB_ORDER)}
journals_meta = (
    df[["journal", "publisher"]]
    .drop_duplicates()
    .assign(rank=lambda d: d["publisher"].map(pub_rank).fillna(99))
    .sort_values(["rank", "journal"])
    .reset_index(drop=True)
)

n_j = len(journals_meta)
ncols = 5
nrows = int(np.ceil(n_j / ncols))
y_max = max(float(np.ceil(np.percentile(df["cites_norm"], 96) * 1.15 * 2) / 2), 2.0)

fig, axes = plt.subplots(nrows, ncols, figsize=(18, 3.0 * nrows + 1.2), dpi=300)
axes = np.array(axes).reshape(-1)
fig.suptitle("Figure S5. JIF-normalized citation rate vs. active voice across all individual journals", fontsize=15, fontweight="bold", y=0.995)

x_grid = np.linspace(0.25, 0.98, 120)

for idx, row in journals_meta.iterrows():
    ax = axes[idx]
    journal = row["journal"]
    pub = row["publisher"]
    color = PALETTE.get(pub, "#1f77b4")

    sub = df[df["journal"] == journal].copy()
    res = stats.linregress(sub["active_ratio"], sub["cites_norm"])

    y_hat = res.intercept + res.slope * x_grid
    n_s = len(sub)
    xm_s = sub["active_ratio"].mean()
    sxx_s = np.sum((sub["active_ratio"] - xm_s) ** 2)
    dof_s = max(n_s - 2, 1)
    se_s = np.sqrt(np.sum((sub["cites_norm"] - (res.intercept + res.slope * sub["active_ratio"])) ** 2) / dof_s)
    ci_s = stats.t.ppf(0.975, dof_s) * se_s * np.sqrt(1.0 / n_s + (x_grid - xm_s) ** 2 / max(sxx_s, 1e-9))

    ax.scatter(sub["active_ratio"], sub["cites_norm"], color=color, alpha=0.14, s=9, edgecolors="none", zorder=1)
    ax.fill_between(x_grid, np.clip(y_hat - ci_s, 0, y_max), np.clip(y_hat + ci_s, 0, y_max), color=color, alpha=0.18, zorder=2)
    ax.plot(x_grid, y_hat, color=color, linewidth=1.7, zorder=3)

    sub["qbin"] = pd.qcut(sub["active_ratio"], q=5, duplicates="drop")
    q_agg = sub.groupby("qbin", observed=True).agg(xm=("active_ratio", "mean"), ym=("cites_norm", "mean"), sem=("cites_norm", "sem"))
    ax.errorbar(q_agg["xm"], q_agg["ym"], yerr=1.96 * q_agg["sem"], fmt="o", color=color, markersize=3.5, capsize=2.0, zorder=4)

    short_name = journal.replace("_", " ")
    if len(short_name) > 30:
        short_name = short_name[:28] + "…"
    ax.set_title(f"{short_name} (n={len(sub)})", fontsize=8.8, fontweight="bold", color=color, pad=5)

    ax.set_xlim(0.25, 1.0)
    ax.set_xticks(X_TICKS)
    ax.set_ylim(0.0, y_max)
    ax.tick_params(labelsize=7.5)
    if idx % ncols == 0:
        ax.set_ylabel("Cites/yr ÷ JIF", fontsize=8.5)
    if idx >= (nrows - 1) * ncols:
        ax.set_xlabel("Active voice", fontsize=8.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(
        0.96, 0.92, f"b={res.slope:+.4f}\np={fmt_p(res.pvalue)} {p_stars(res.pvalue)}",
        transform=ax.transAxes, fontsize=7.2, family="monospace", va="top", ha="right",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="gray", alpha=0.92),
        zorder=10, clip_on=False
    )

for empty_idx in range(n_j, len(axes)):
    axes[empty_idx].axis("off")

pubs_present = [p for p in PUB_ORDER if p in df["publisher"].unique()]
legend_handles = [
    Line2D((0,), (0,), marker="o", color=PALETTE[p], label=p, markersize=6, linewidth=1.6)
    for p in pubs_present
]
fig.legend(handles=legend_handles, title="Publisher", loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=len(pubs_present), frameon=True, fontsize=8.5, title_fontsize=9)

plt.tight_layout(rect=(0.0, 0.0, 1.0, 0.945))
out_s5 = os.path.join(BASE, "figures", "figS5_all_journals_jif_normalized_grid.png")
plt.savefig(out_s5, dpi=300, bbox_inches="tight")
print(f"Wrote {out_s5}")
