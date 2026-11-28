import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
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

pubs = [p for p in PUB_ORDER if p in df["publisher"].unique()]

# --- Figure S1: Passive Voice Over Time (Mirror of Figure 1) ---
if "passive_ratio" not in df.columns and "passive_voice_ratio" in df.columns:
    df["passive_ratio"] = df["passive_voice_ratio"]
if "passive_ratio" not in df.columns:
    df["passive_ratio"] = 1.0 - df["active_ratio"]

ncols = 3
nrows = int(np.ceil(len(pubs) / ncols))
ratios = (1.35,) + (1.0,) * nrows

fig = plt.figure(figsize=(15, 4.4 + 3.2 * nrows), dpi=300)
gs = gridspec.GridSpec(nrows + 1, ncols, height_ratios=ratios, hspace=0.45, wspace=0.28)
fig.suptitle("Figure S1. Passive voice usage over time across publishers (2005–2025)", fontsize=15, fontweight="bold", y=0.98)

ax_top = fig.add_subplot(gs[0, :])
ax_top.text(-0.06, 1.08, "(a)", transform=ax_top.transAxes, fontsize=13, fontweight="bold", va="top")
ax_top.set_title("Overall sample-wide passive voice trajectory", loc="left", fontsize=11.5, fontweight="bold", pad=10)

grp_all = df.groupby("year")["passive_ratio"].agg(["mean", "count", "sem"]).reindex(TARGET_YEARS)
res_all = stats.linregress(df["year"], df["passive_ratio"])
overall_mean = df["passive_ratio"].mean()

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
ax_top.set_ylabel("Passive voice proportion", fontsize=10.5)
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
    grp = sub.groupby("year")["passive_ratio"].agg(["mean", "count", "sem"]).reindex(TARGET_YEARS).dropna(subset=["mean"])
    res = stats.linregress(sub["year"], sub["passive_ratio"])

    ax.axhline(sub["passive_ratio"].mean(), color="gray", linestyle=":", linewidth=0.9, zorder=1)
    ax.plot(x_grid, res.intercept + res.slope * x_grid, color="gray", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.fill_between(grp.index, grp["mean"] - 1.96 * grp["sem"], grp["mean"] + 1.96 * grp["sem"], color=color, alpha=0.18, zorder=3)
    ax.plot(grp.index, grp["mean"], "-o", color=color, linewidth=1.8, markersize=4.5, zorder=4)

    ax.set_title(f"{pub} (n={len(sub)})", fontsize=10, fontweight="bold", color=color, pad=6)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks(Y_TICKS)
    ax.set_xlim(2004, 2026)
    ax.set_xticks(TARGET_YEARS)
    ax.tick_params(labelsize=8.5)
    ax.set_ylabel("Passive voice", fontsize=9)
    ax.set_xlabel("Year", fontsize=9)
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

out_s1 = os.path.join(BASE, "figures", "figS1_passive_voice_temporal.png")
plt.savefig(out_s1, dpi=300, bbox_inches="tight")
plt.close(fig)
print(f"Wrote {out_s1}")

# --- Figure S2: Journal Impact Factor vs. Active Voice, Raw Citations, & JIF-Normalized Citations ---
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
fig.suptitle("Figure S2. Journal Impact Factor (JIF) relationships with active voice and citation rates", fontsize=14.5, fontweight="bold", y=0.99)

# Panel (a): Journal prestige vs. active voice usage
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
    f"Journal-level OLS (n={len(j_agg)}):\nb = {res_j1.slope:+.4f} per log10(JIF)\nR² = {res_j1.rvalue**2:.3f}, p = {fmt_p(res_j1.pvalue)} {p_stars(res_j1.pvalue)}",
    transform=ax1.transAxes, fontsize=8.2, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.92), zorder=10
)
ax1.set_ylim(0.35, 0.95)
ax1.set_xlabel("log10(Journal Impact Factor)", fontsize=10)
ax1.set_ylabel("Journal mean active voice (± 95% CI)", fontsize=10)
ax1.set_title("Journal prestige vs. active voice", fontsize=11, fontweight="bold", loc="left")
ax1.legend(frameon=True, fontsize=7.8, loc="upper right")
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

# Shared decile bin assignment for Panels (b) and (c)
j_df["bin"] = pd.qcut(j_df["active_ratio"], q=10, duplicates="drop")
xg2 = np.linspace(0.25, 0.98, 120)

# Panel (b): Unnormalized citation rate vs. active voice
ax2.text(-0.15, 1.06, "(b)", transform=ax2.transAxes, fontsize=13, fontweight="bold", va="top")
res_raw = stats.linregress(j_df["active_ratio"], j_df["citations_per_year"])
ax2.scatter(j_df["active_ratio"], j_df["citations_per_year"], color="#555555", alpha=0.10, s=10, edgecolors="none", zorder=1)
ax2.plot(xg2, res_raw.intercept + res_raw.slope * xg2, color="black", linewidth=1.8, zorder=3)

b_raw = j_df.groupby("bin", observed=True).agg(xm=("active_ratio", "mean"), ym=("citations_per_year", "mean"), sem=("citations_per_year", "sem"))
ax2.errorbar(b_raw["xm"], b_raw["ym"], yerr=1.96 * b_raw["sem"], fmt="o", color="#d62728", markersize=5.5, capsize=3, zorder=4)

y_cap_raw = max(float(np.percentile(j_df["citations_per_year"], 96) * 1.2), 10.0)
ax2.set_ylim(0.0, y_cap_raw)
ax2.set_xlim(0.25, 1.0)
ax2.text(
    0.04, 0.94,
    f"Paper-level OLS (n={len(j_df)}):\nb = {res_raw.slope:+.2f} cites/yr\nR² = {res_raw.rvalue**2:.3f}, p = {fmt_p(res_raw.pvalue)} {p_stars(res_raw.pvalue)}",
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
ax3.set_ylim(0.0, y_cap_norm)
ax3.set_xlim(0.25, 1.0)
ax3.text(
    0.04, 0.94,
    f"Paper-level OLS (n={len(j_df)}):\nb = {res_norm.slope:+.4f} (SE={res_norm.stderr:.4f})\nR² = {res_norm.rvalue**2:.3f}, p = {fmt_p(res_norm.pvalue)} {p_stars(res_norm.pvalue)}",
    transform=ax3.transAxes, fontsize=8.2, family="monospace", va="top",
    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.92), zorder=10
)
ax3.set_xlabel("Active voice proportion", fontsize=10)
ax3.set_ylabel("JIF-normalized citations (cites/yr ÷ JIF)", fontsize=10)
ax3.set_title("JIF-normalized rate vs. active voice", fontsize=11, fontweight="bold", loc="left")
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)

out_s2 = os.path.join(BASE, "figures", "figS2_jif_and_raw_citations.png")
plt.savefig(out_s2, dpi=300, bbox_inches="tight")
plt.close(fig)
print(f"Wrote {out_s2}")

# --- Figure S3: All Individual Journals Temporal Slopes Forest Plot ---
j_slopes = list()
for (journal, pub), sub in df.groupby(["journal", "publisher"]):
    if len(sub) >= 10 and sub["year"].nunique() >= 2:
        res = stats.linregress(sub["year"], sub["active_ratio"])
        j_slopes.append({
            "journal": journal,
            "publisher": pub,
            "n": len(sub),
            "slope": res.slope,
            "se": res.stderr,
            "p": res.pvalue,
        })

sdf = pd.DataFrame(j_slopes).sort_values("slope").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(10, 0.34 * len(sdf) + 2.2), dpi=300)
fig.suptitle("Figure S3. Per-journal temporal trends in active voice (2005–2025)", fontsize=13.5, fontweight="bold", y=0.99)
ax.axvline(0.0, color="gray", linestyle="--", linewidth=1.1, zorder=1)
ax.axvline(stats.linregress(df["year"], df["active_ratio"]).slope, color="black", linestyle=":", linewidth=1.1, zorder=1)
for idx, row in sdf.iterrows():
    c = PALETTE.get(row["publisher"], "#1f77b4")
    ax.errorbar(row["slope"], idx, xerr=1.96 * row["se"], fmt="o", color=c, markersize=5, elinewidth=1.4, capsize=2.5, zorder=4)
    stars = p_stars(row["p"])
    if stars != "n.s.":
        ax.text(row["slope"] + 1.96 * row["se"] + 0.0003, idx, stars, va="center", fontsize=8.5, fontweight="bold", color=c)
legend_handles = [
Line2D((0,), (0,), marker="o", color=PALETTE[p], label=p, markersize=6, linewidth=1.5)
for p in pubs
]
ax.legend(handles=legend_handles, title="Publisher", loc="lower right", frameon=True, fontsize=8, title_fontsize=8.5)
ax.set_yticks(range(len(sdf)))
ax.set_yticklabels([f"{r['journal'].replace('_', ' ')} (n={r['n']})" for _, r in sdf.iterrows()], fontsize=8)
ax.set_xlabel("OLS temporal slope (change in active voice proportion per year ± 95% CI)", fontsize=10)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
out_s3 = os.path.join(BASE, "figures", "figS3_all_journals_temporal_slopes.png")
plt.savefig(out_s3, dpi=300, bbox_inches="tight")
plt.close(fig)
print(f"Wrote {out_s3}")
