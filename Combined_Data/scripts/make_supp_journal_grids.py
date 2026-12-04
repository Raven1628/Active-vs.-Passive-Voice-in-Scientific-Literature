import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "n.s."

def fmt_p(p):
    return f"{p:.3g}" if p >= 0.001 else f"{p:.2e}"

# Sort journals by publisher order, then alphabetically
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

fig, axes = plt.subplots(nrows, ncols, figsize=(18, 3.0 * nrows + 1.2), dpi=300)
axes = np.array(axes).reshape(-1)
fig.suptitle("Figure S3. Active voice usage over time across all individual journals (2005–2025)", fontsize=15, fontweight="bold", y=0.995)

x_grid = np.linspace(2005, 2025, 100)

for idx, row in journals_meta.iterrows():
    ax = axes[idx]
    journal = row["journal"]
    pub = row["publisher"]
    color = PALETTE.get(pub, "#1f77b4")

    sub = df[df["journal"] == journal]
    grp = sub.groupby("year")["active_ratio"].agg(["mean", "count", "sem"]).reindex(TARGET_YEARS).dropna(subset=["mean"]).fillna({"sem": 0.0})
    res = stats.linregress(sub["year"], sub["active_ratio"])

    ax.axhline(sub["active_ratio"].mean(), color="gray", linestyle=":", linewidth=0.9, zorder=1)
    ax.plot(x_grid, res.intercept + res.slope * x_grid, color="gray", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.fill_between(grp.index, grp["mean"] - 1.96 * grp["sem"], grp["mean"] + 1.96 * grp["sem"], color=color, alpha=0.18, zorder=3)
    ax.plot(grp.index, grp["mean"], "-o", color=color, linewidth=1.7, markersize=4.0, zorder=4)

    short_name = journal.replace("_", " ")
    if len(short_name) > 30:
        short_name = short_name[:28] + "…"
    ax.set_title(f"{short_name} (n={len(sub)})", fontsize=8.8, fontweight="bold", color=color, pad=5)

    ax.set_ylim(0.0, 1.0)
    ax.set_yticks(Y_TICKS)
    ax.set_xlim(2004, 2026)
    ax.set_xticks(TARGET_YEARS)
    ax.tick_params(labelsize=7.5)
    if idx % ncols == 0:
        ax.set_ylabel("Active voice", fontsize=8.5)
    if idx >= (nrows - 1) * ncols:
        ax.set_xlabel("Year", fontsize=8.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(
        0.96, 0.08, f"b={res.slope:+.4f}\np={fmt_p(res.pvalue)} {p_stars(res.pvalue)}",
        transform=ax.transAxes, fontsize=7.2, family="monospace", va="bottom", ha="right",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="gray", alpha=0.92),
        zorder=10, clip_on=False
    )

for empty_idx in range(n_j, len(axes)):
    axes[empty_idx].axis("off")

pubs_present = [p for p in PUB_ORDER if p in df["publisher"].unique()]
legend_handles = [
    Line2D([0], [0], marker="o", color=PALETTE[p], label=p, markersize=6, linewidth=1.6)
    for p in pubs_present
]
fig.legend(handles=legend_handles, title="Publisher", loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=len(pubs_present), frameon=True, fontsize=8.5, title_fontsize=9)

plt.tight_layout(rect=[0, 0, 1, 0.945])
out_s4 = os.path.join(BASE, "figures", "figS3_all_journals_temporal_grid.png")
plt.savefig(out_s4, dpi=300, bbox_inches="tight")
print(f"Wrote {out_s4}")
