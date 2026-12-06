import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))

PUB_ORDER = ("Wiley", "Elsevier", "Springer Nature", "Oxford University Press", "MDPI", "Taylor & Francis")
PALETTE = {
    "Wiley": "#1f77b4",
    "Elsevier": "#ff7f0e",
    "Springer Nature": "#2ca02c",
    "Oxford University Press": "#d62728",
    "MDPI": "#9467bd",
    "Taylor & Francis": "#8c564b",
}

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

j_df = df.dropna(subset=["jif", "active_ratio", "citations_per_year"]).copy()
j_df = j_df[j_df["jif"] > 0].copy()
if "cites_norm" not in j_df.columns:
    j_df["cites_norm"] = j_df["citations_per_year"] / j_df["jif"]

j_agg = j_df.groupby(["journal", "publisher"], as_index=False).agg(
    jif=("jif", "first"),
    mean_active=("active_ratio", "mean"),
    sem_active=("active_ratio", "sem"),
    mean_cites=("citations_per_year", "mean"),
    n=("active_ratio", "count"),
)

fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18.5, 5.5), dpi=300, gridspec_kw={"wspace": 0.32})
fig.suptitle("Journal Impact Factor (JIF) relationships with active voice and citation rates", fontsize=14.5, fontweight="bold", y=0.99)

# Panel (a): Journal Impact Factor (JIF) vs. active voice usage
ax1.text(-0.15, 1.06, "(a)", transform=ax1.transAxes, fontsize=13, fontweight="bold", va="top")
j_agg["log_jif"] = np.log10(j_agg["jif"])
res_j1 = stats.linregress(j_agg["log_jif"], j_agg["mean_active"])
xg1 = np.linspace(j_agg["log_jif"].min() - 0.05, j_agg["log_jif"].max() + 0.05, 100)
ax1.plot(xg1, res_j1.intercept + res_j1.slope * xg1, color="black", linestyle="--", linewidth=1.3, zorder=2)

for pub in pubs:
    sub = j_agg[j_agg["publisher"] == pub]
    ax1.errorbar(
        sub["log_jif"], sub["mean_active"], yerr=1.96 * sub["sem_active"],
        fmt="o", color=PALETTE.get(pub, "#1f77b4"), markersize=7, capsize=3, label=pub, zorder=4
    )

ax1.text(
    0.04, 0.94,
    f"Journal-level OLS (n={len(j_agg)}):\nb = {res_j1.slope:+.4f} per log10(JIF)\nR² = {res_j1.rvalue**2:.4f}, p = {fmt_p(res_j1.pvalue)} {p_stars(res_j1.pvalue)}",
    transform=ax1.transAxes, fontsize=8.2, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.92), zorder=10
)
ax1.set_ylim(0.35, 0.95)
ax1.set_xlabel("log10(Journal Impact Factor)", fontsize=10)
ax1.set_ylabel("Journal mean active voice (± 95% CI)", fontsize=10)
ax1.set_title("Journal Impact Factor (JIF) vs. active voice", fontsize=11, fontweight="bold", loc="left")
ax1.legend(frameon=True, fontsize=7.8, loc="upper right")
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

j_df["bin"] = pd.qcut(j_df["active_ratio"], q=10, duplicates="drop")
xg2 = np.linspace(0.25, 0.98, 120)

# Panel (b): Raw citation rate vs. active voice
ax2.text(-0.15, 1.06, "(b)", transform=ax2.transAxes, fontsize=13, fontweight="bold", va="top")
res_raw = stats.linregress(j_df["active_ratio"], j_df["citations_per_year"])
ax2.scatter(j_df["active_ratio"], j_df["citations_per_year"], color="#555555", alpha=0.10, s=10, edgecolors="none", zorder=1)
ax2.plot(xg2, res_raw.intercept + res_raw.slope * xg2, color="black", linewidth=1.8, zorder=3)

b_raw = j_df.groupby("bin", observed=True).agg(xm=("active_ratio", "mean"), ym=("citations_per_year", "mean"), sem=("citations_per_year", "sem"))
ax2.errorbar(b_raw["xm"], b_raw["ym"], yerr=1.96 * b_raw["sem"], fmt="o", color="#d62728", markersize=5.5, capsize=3, zorder=4)

y_cap_raw = max(float(np.percentile(j_df["citations_per_year"], 96) * 1.2), 10.0)
ax2.set_ylim(0.0, 55.0)
ax2.set_xlim(0.25, 1.0)
ax2.text(
    0.04, 0.94,
    f"Paper-level OLS (n={len(j_df)}):\nb = {res_raw.slope:+.2f} cites/yr\nR² = {res_raw.rvalue**2:.4f}, p = {fmt_p(res_raw.pvalue)} {p_stars(res_raw.pvalue)}",
    transform=ax2.transAxes, fontsize=8.2, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.92), zorder=10
)
ax2.set_xlabel("Active voice proportion", fontsize=10)
ax2.set_ylabel("Raw citations per year", fontsize=10)
ax2.set_title("Raw citation rate vs. active voice", fontsize=11, fontweight="bold", loc="left")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

# Panel (c): JIF-normalized citation rate vs. active voice
ax3.text(-0.15, 1.06, "(c)", transform=ax3.transAxes, fontsize=13, fontweight="bold", va="top")
res_norm = stats.linregress(j_df["active_ratio"], j_df["cites_norm"])
ax3.scatter(j_df["active_ratio"], j_df["cites_norm"], color="#555555", alpha=0.10, s=10, edgecolors="none", zorder=1)
ax3.plot(xg2, res_norm.intercept + res_norm.slope * xg2, color="black", linewidth=1.8, zorder=3)

b_norm = j_df.groupby("bin", observed=True).agg(xm=("active_ratio", "mean"), ym=("cites_norm", "mean"), sem=("cites_norm", "sem"))
ax3.errorbar(b_norm["xm"], b_norm["ym"], yerr=1.96 * b_norm["sem"], fmt="o", color="#1f77b4", markersize=5.5, capsize=3, zorder=4)

y_cap_norm = max(float(np.ceil(np.percentile(j_df["cites_norm"], 97) * 1.15 * 2) / 2), 2.5)
ax3.set_ylim(0.0, 6.5)
ax3.set_xlim(0.25, 1.0)
ax3.text(
    0.04, 0.94,
    f"Paper-level OLS (n={len(j_df)}):\nb = {res_norm.slope:+.4f} (SE={res_norm.stderr:.4f})\nR² = {res_norm.rvalue**2:.4f}, p = {fmt_p(res_norm.pvalue)} {p_stars(res_norm.pvalue)}",
    transform=ax3.transAxes, fontsize=8.2, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.92), zorder=10
)
ax3.set_xlabel("Active voice proportion", fontsize=10)
ax3.set_ylabel("JIF-normalized citations (cites/yr ÷ JIF)", fontsize=10)
ax3.set_title("JIF-normalized citation rate vs. active voice", fontsize=11, fontweight="bold", loc="left")
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)

out_fig4 = os.path.join(BASE, "figures", "fig4_jif_and_citation_rates.png")
plt.savefig(out_fig4, dpi=300, bbox_inches="tight")
plt.close(fig)
print(f"Wrote {out_fig4}")
