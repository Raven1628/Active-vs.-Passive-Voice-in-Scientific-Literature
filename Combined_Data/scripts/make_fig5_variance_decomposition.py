import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))
df = df.dropna(subset=["active_ratio", "publisher", "journal"]).copy()

PALETTE = {
    "Wiley": "#1f77b4",
    "Elsevier": "#ff7f0e",
    "Nature / Springer": "#2ca02c",
    "Oxford University Press": "#d62728",
    "MDPI": "#9467bd",
    "Taylor & Francis": "#8c564b",
}

# 1. Nested Variance Decomposition via REML Mixed-Effects Model
df["pub_journal"] = df["publisher"] + "::" + df["journal"]
vc = {"journal": "0 + C(pub_journal)"}
mlm = smf.mixedlm("active_ratio ~ 1", data=df, groups=df["publisher"], vc_formula=vc).fit(reml=True)

var_pub = float(mlm.cov_re.iloc) if mlm.cov_re.size > 0 else 0.0
var_journal = float(mlm.vcomp) if len(mlm.vcomp) > 0 else 0.0
var_resid = float(mlm.scale)
var_total = var_pub + var_journal + var_resid

pct_pub = 100.0 * var_pub / var_total
pct_journal = 100.0 * var_journal / var_total
pct_resid = 100.0 * var_resid / var_total

# Sequential (Type I) Sum-of-Squares Eta-Squared (Publisher vs Journal-within-Publisher)
ols_seq = smf.ols("active_ratio ~ C(publisher) + C(pub_journal)", data=df).fit()
anova_t1 = sm.stats.anova_lm(ols_seq, typ=1)
ss_pub = float(anova_t1.loc["C(publisher)", "sum_sq"])
ss_j_within = float(anova_t1.loc["C(pub_journal)", "sum_sq"])
ss_resid = float(anova_t1.loc["Residual", "sum_sq"])
ss_total = ss_pub + ss_j_within + ss_resid

eta_pub = 100.0 * ss_pub / ss_total
eta_j_within = 100.0 * ss_j_within / ss_total
eta_resid = 100.0 * ss_resid / ss_total

summary_lines = [
    "==============================================================================",
    "BETWEEN-PUBLISHER VS. WITHIN-PUBLISHER VARIANCE DECOMPOSITION",
    "==============================================================================",
    f"Total N = {len(df)} papers | {df['publisher'].nunique()} publishers | {df['journal'].nunique()} journals",
    "",
    "--- 1. Random-Effects Variance Components (REML Mixed Model) ---",
    f"  Between-Publisher variance:              {var_pub:.5f} ({pct_pub:5.1f}%)",
    f"  Within-Publisher (Between-Journal) var:  {var_journal:.5f} ({pct_journal:5.1f}%)",
    f"  Within-Journal (Paper-level) residual:   {var_resid:.5f} ({pct_resid:5.1f}%)",
    f"  Total variance:                          {var_total:.5f} (100.0%)",
    "",
    "--- 2. Nested Sum-of-Squares Partitioning (Eta-Squared / R2 Share) ---",
    f"  Between-Publisher share:                 {eta_pub:5.1f}%  (F={anova_t1.loc['C(publisher)', 'F']:.2f}, p={anova_t1.loc['C(publisher)', 'PR(>F)']:.2e})",
    f"  Within-Publisher (Journal) share:        {eta_j_within:5.1f}%  (F={anova_t1.loc['C(pub_journal)', 'F']:.2f}, p={anova_t1.loc['C(pub_journal)', 'PR(>F)']:.2e})",
    f"  Within-Journal (Paper-to-Paper) share:   {eta_resid:5.1f}%",
    "",
    "--- 3. Within-Publisher Spread (Journal Means & One-Way ANOVA per Publisher) ---",
]

for pub, sub in df.groupby("publisher"):
    j_means = sub.groupby("journal")["active_ratio"].mean()
    j_groups = [g["active_ratio"].values for _, g in sub.groupby("journal")]
    f_w, p_w = stats.f_oneway(*j_groups)
    summary_lines.append(
        f"  {pub:25s} | mean={sub['active_ratio'].mean():.3f} (SD={sub['active_ratio'].std():.3f}) | "
        f"journal range=[{j_means.min():.3f}, {j_means.max():.3f}] | within-pub F={f_w:6.2f}, p={p_w:.2e}"
    )

out_txt = os.path.join(BASE, "manuscript", "VARIANCE_DECOMPOSITION.txt")
with open(out_txt, "w") as f:
    f.write("\n".join(summary_lines) + "\n")
print("\n".join(summary_lines))

# 2. Build Figure: Grouped Journal-within-Publisher + Variance Partitioning Bar
pub_order = df.groupby("publisher")["active_ratio"].mean().sort_values().index.tolist()
pub_rank = {p: i for i, p in enumerate(pub_order)}

j_stats = df.groupby(["publisher", "journal"], as_index=False).agg(
    mean=("active_ratio", "mean"),
    sem=("active_ratio", "sem"),
    sd=("active_ratio", "std"),
    n=("active_ratio", "count"),
)
j_stats["pub_rank"] = j_stats["publisher"].map(pub_rank)
j_stats = j_stats.sort_values(["pub_rank", "mean"]).reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(
    2, 1,
    figsize=(14, 0.36 * len(j_stats) + 3.4),
    dpi=300,
    gridspec_kw={"height_ratios": (len(j_stats), 3.4), "hspace": 0.30},
)

ax1.text(-0.14, 1.03, "(a)", transform=ax1.transAxes, fontsize=13, fontweight="bold", va="top")
ax1.set_title("Figure 5. Between- and within-publisher variation in active voice usage", loc="left", fontsize=12.5, fontweight="bold", pad=10)

y_positions = list()
y_labels = list()
curr_y = 0

for pub in pub_order:
    sub_j = j_stats[j_stats["publisher"] == pub]
    sub_papers = df[df["publisher"] == pub]["active_ratio"]
    p_mean = sub_papers.mean()
    p_q25, p_q75 = sub_papers.quantile(0.25), sub_papers.quantile(0.75)
    color = PALETTE.get(pub, "#1f77b4")

    y_start = curr_y - 0.45
    y_end = curr_y + len(sub_j) - 0.55

    ax1.axhspan(y_start, y_end, color=color, alpha=0.07, zorder=0)
    ax1.fill_betweenx([y_start, y_end], p_q25, p_q75, color=color, alpha=0.12, zorder=1)
    ax1.plot([p_mean, p_mean], [y_start, y_end], color=color, linestyle="--", linewidth=1.6, zorder=2)

    ax1.text(
        0.985, (y_start + y_end) / 2.0,
        f"{pub}\n(mean={p_mean:.3f})",
        va="center", ha="right", fontsize=8.5, fontweight="bold", color=color,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=color, alpha=0.88), zorder=5
    )

    for _, row in sub_j.iterrows():
        ax1.errorbar(
            row["mean"], curr_y, xerr=1.96 * row["sem"],
            fmt="o", color=color, markersize=5.5, elinewidth=1.5, capsize=2.5, zorder=4
        )
        y_positions.append(curr_y)
        y_labels.append(f"{row['journal'].replace('_', ' ')} (n={int(row['n'])})")
        curr_y += 1

    curr_y += 0.65

ax1.axvline(df["active_ratio"].mean(), color="black", linestyle=":", linewidth=1.1, zorder=1)
ax1.set_yticks(y_positions)
ax1.set_yticklabels(y_labels, fontsize=8)
ax1.set_xlim(0.35, 1.02)
ax1.set_ylim(-0.7, curr_y - 0.4)
ax1.set_xlabel("Mean active voice proportion (± 95% CI; dashed line = publisher mean; shaded = publisher IQR)", fontsize=9.5)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

# Panel (b): Stacked Horizontal Bars comparing REML Variance Components & Nested Sum-of-Squares Share
ax2.text(-0.14, 1.18, "(b)", transform=ax2.transAxes, fontsize=13, fontweight="bold", va="top")
ax2.set_title("Hierarchical variance partitioning across levels", loc="left", fontsize=11.5, fontweight="bold", pad=8)

rows_bar = (
    ("Nested ANOVA (η² share)", (eta_pub, eta_j_within, eta_resid)),
    ("REML Mixed Model (ICC)", (pct_pub, pct_journal, pct_resid)),
)
labels_comp = ("Between Publishers", "Within Publisher (Between Journals)", "Within Journal (Paper-to-Paper)")
colors_comp = ("#1f77b4", "#ff7f0e", "#7f7f7f")

for y_idx, (row_lbl, vals) in enumerate(rows_bar):
    left = 0.0
    for comp_lbl, val, col in zip(labels_comp, vals, colors_comp):
        lbl = comp_lbl if y_idx == 0 else None
        ax2.barh([y_idx], [val], left=left, height=0.52, color=col, alpha=0.85, edgecolor="white", linewidth=1.5, label=lbl)
        if val >= 5.5:
            ax2.text(left + val / 2.0, y_idx, f"{val:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=9.5)
        left += val

ax2.set_xlim(0, 100)
ax2.set_yticks([0, 1])
ax2.set_yticklabels([r for r, _ in rows_bar], fontsize=9)
ax2.set_xlabel("Percentage of total variance in active voice usage (%)", fontsize=10)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.45), ncol=3, frameon=True, fontsize=8.5)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

out_fig = os.path.join(BASE, "figures", "fig5_between_and_within_publisher_variance.png")
plt.savefig(out_fig, dpi=300, bbox_inches="tight")
print(f"\nWrote {out_fig}")
