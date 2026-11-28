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

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.5, 7.8), dpi=300, gridspec_kw={"width_ratios": (1.0, 1.35), "wspace": 0.72})
fig.suptitle("Figure 2. Active voice distribution across publishers and individual journals", fontsize=14, fontweight="bold", y=0.98)

# Panel (a): By Publisher
ax1.text(-0.14, 1.05, "(a)", transform=ax1.transAxes, fontsize=13, fontweight="bold", va="top")
pub_order = df.groupby("publisher")["active_ratio"].mean().sort_values().index.tolist()
groups = [df[df["publisher"] == p]["active_ratio"].values for p in pub_order]
f_pub, p_pub = stats.f_oneway(*groups)

bp = ax1.boxplot(groups, vert=False, patch_artist=True, widths=0.55, showfliers=False, medianprops=dict(color="black", linewidth=1.5))
for patch, pub in zip(bp["boxes"], pub_order):
    patch.set_facecolor(PALETTE.get(pub, "#1f77b4"))
    patch.set_alpha(0.65)

means = [g.mean() for g in groups]
ax1.scatter(means, range(1, len(pub_order) + 1), color="black", zorder=5, s=35, label="Publisher mean")
ax1.axvline(df["active_ratio"].mean(), color="gray", linestyle=":", linewidth=1.1, label="Overall mean")

ax1.set_yticks(range(1, len(pub_order) + 1))
ax1.set_yticklabels([f"{p}\n(n={len(df[df['publisher']==p])})" for p in pub_order], fontsize=9)
ax1.set_xlim(0.18, 1.03)
ax1.set_ylim(0.4, len(pub_order) + 0.95)
ax1.set_xlabel("Active voice proportion", fontsize=10)
ax1.set_title("By publisher", fontsize=11, fontweight="bold", loc="left")
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, frameon=True, fontsize=8.5)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.text(
    0.04, 0.97, f"One-way ANOVA\nF({len(pub_order)-1}, {len(df)-len(pub_order)}) = {f_pub:.2f}\np = {p_pub:.2e}",
    transform=ax1.transAxes, fontsize=8.5, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.9)
)

# Panel (b): Ranked Journal Means +/- 95% CI
ax2.text(-0.35, 1.05, "(b)", transform=ax2.transAxes, fontsize=13, fontweight="bold", va="top")
j_stats = df.groupby(["journal", "publisher"])["active_ratio"].agg(["mean", "sem", "count"]).reset_index()
j_stats = j_stats.sort_values("mean").reset_index(drop=True)
j_groups = [df[df["journal"] == j]["active_ratio"].values for j in j_stats["journal"]]
f_j, p_j = stats.f_oneway(*j_groups)

y_pos = np.arange(len(j_stats))
for idx, row in j_stats.iterrows():
    c = PALETTE.get(row["publisher"], "#1f77b4")
    ax2.errorbar(row["mean"], idx, xerr=1.96 * row["sem"], fmt="o", color=c, markersize=5, elinewidth=1.4, capsize=2.5)

ax2.axvline(df["active_ratio"].mean(), color="gray", linestyle=":", linewidth=1.1)
ax2.set_yticks(y_pos)
ax2.set_yticklabels([f"{r['journal'].replace('_', ' ')} (n={int(r['count'])})" for _, r in j_stats.iterrows()], fontsize=7.5)
ax2.set_xlim(0.26, 0.95)
ax2.set_xlabel("Mean active voice proportion (± 95% CI)", fontsize=10)
ax2.set_title("By individual journal (ranked)", fontsize=11, fontweight="bold", loc="left")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.text(
    0.03, 0.95, f"Journal ANOVA\nF({len(j_stats)-1}, {len(df)-len(j_stats)}) = {f_j:.2f}\np = {p_j:.2e}",
    transform=ax2.transAxes, fontsize=8.5, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.9)
)

pubs_present = [p for p in PUB_ORDER if p in df["publisher"].unique()]
legend_handles = [
    Line2D([0], [0], marker="o", color=PALETTE[p], label=p, markersize=6, linewidth=1.5)
    for p in pubs_present
]
ax2.legend(handles=legend_handles, title="Publisher", loc="lower right", frameon=True, fontsize=8, title_fontsize=8.5)

out = os.path.join(BASE, "figures", "fig2_journal_publisher_distributions.png")
plt.savefig(out, dpi=300, bbox_inches="tight")
print(f"Wrote {out}")
