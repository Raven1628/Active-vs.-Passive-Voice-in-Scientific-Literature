import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import statsmodels.formula.api as smf

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))
df = df.dropna(subset=["active_ratio", "citations_per_year", "jif", "year", "publisher", "journal"]).copy()

# Fit primary HC3 OLS models on full sample
formulas = (
    ("Model 1:\nActive voice only", "citations_per_year ~ active_ratio"),
    ("Model 2:\n+ JIF", "citations_per_year ~ active_ratio + jif"),
    ("Model 3:\n+ Year", "citations_per_year ~ active_ratio + jif + year"),
    ("Model 4:\n+ Publisher FE", "citations_per_year ~ active_ratio + jif + year + C(publisher)"),
    ("Model 5:\n+ Journal FE", "citations_per_year ~ active_ratio + jif + year + C(journal)"),
)

fitted_ols = list()
for label, fml in formulas:
    mod = smf.ols(fml, data=df).fit(cov_type="HC3")
    fitted_ols.append((label, fml, mod))

# Fast matrix-based bootstrap (1,000 resamples) for OLS active_ratio slopes
rng = np.random.default_rng(42)
n_ols = len(df)
boot_idx = rng.integers(0, n_ols, size=(1000, n_ols))

boot_slopes = list()
for label, fml, mod in fitted_ols:
    y = mod.model.endog
    X = mod.model.exog
    act_col = mod.model.exog_names.index("active_ratio")
    samples = np.empty(1000)
    for b_i in range(1000):
        idx_b = boot_idx[b_i]
        beta, _, _, _ = np.linalg.lstsq(X[idx_b], y[idx_b], rcond=None)
        samples[b_i] = beta[act_col]
    boot_slopes.append(samples)

# Fit primary Negative Binomial model on full sample + 300 bootstrap resamples
nb_df = df[df["citations_total"] >= 1].copy()
nb_df["active_10"] = nb_df["active_ratio"] * 10.0
nb_df["log_offset"] = np.log(nb_df["years_since"].clip(lower=1))

nb_mod = smf.glm(
    "citations_total ~ active_10 + jif + C(publisher)",
    data=nb_df,
    family=sm.families.NegativeBinomial(alpha=1.0),
    offset=nb_df["log_offset"]
).fit()

y_nb = nb_mod.model.endog
X_nb = nb_mod.model.exog
off_nb = nb_mod.model.offset
idx_act10 = nb_mod.model.exog_names.index("active_10")
idx_jif = nb_mod.model.exog_names.index("jif")

n_nb = len(nb_df)
nb_boot_idx = rng.integers(0, n_nb, size=(300, n_nb))
boot_irr_act = np.empty(300)
boot_irr_jif = np.empty(300)

for b_i in range(300):
    ib = nb_boot_idx[b_i]
    res_b = sm.GLM(
        y_nb[ib], X_nb[ib],
        family=sm.families.NegativeBinomial(alpha=1.0),
        offset=off_nb[ib]
    ).fit(start_params=nb_mod.params.values, maxiter=30)
    boot_irr_act[b_i] = np.exp(res_b.params[idx_act10])
    boot_irr_jif[b_i] = np.exp(res_b.params[idx_jif])

# Build Figure 4: Violin + Boxplot
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.0), dpi=300, gridspec_kw={"width_ratios": (1.2, 1.0), "wspace": 0.40})
fig.suptitle("Figure 4. Multivariable regression stability and Negative Binomial Incidence Rate Ratios", fontsize=14, fontweight="bold", y=0.98)

# --- Panel (a): OLS Slopes Violin + Embedded Boxplot ---
ax1.text(-0.16, 1.06, "(a)", transform=ax1.transAxes, fontsize=13, fontweight="bold", va="top")
ax1.axvline(0, color="gray", linestyle="--", linewidth=1.1, zorder=1)

positions_a = np.arange(len(fitted_ols))
vp1 = ax1.violinplot(boot_slopes, positions=positions_a, vert=False, widths=0.62, showmeans=False, showmedians=False, showextrema=False)
for body in vp1["bodies"]:
    body.set_facecolor("#1f77b4")
    body.set_edgecolor("#1f77b4")
    body.set_alpha(0.32)

ax1.boxplot(
    boot_slopes, positions=positions_a, vert=False, widths=0.18,
    patch_artist=True, showfliers=False,
    boxprops=dict(facecolor="#1f77b4", edgecolor="black", alpha=0.85),
    medianprops=dict(color="white", linewidth=1.5),
    whiskerprops=dict(color="black", linewidth=1.1),
    capprops=dict(color="black", linewidth=1.1),
    zorder=4
)

all_max_x = max(s.max() for s in boot_slopes)
all_min_x = min(s.min() for s in boot_slopes)

for idx, ((label, _, mod), samp) in enumerate(zip(fitted_ols, boot_slopes)):
    b = mod.params["active_ratio"]
    p = mod.pvalues["active_ratio"]
    ax1.text(
        samp.max() + 0.6, idx,
        f"b={b:+.2f} (p={p:.2e})",
        va="center", ha="left", fontsize=8.5, family="monospace"
    )

ax1.set_yticks(positions_a)
ax1.set_yticklabels([lbl for lbl, _, _ in fitted_ols], fontsize=9.5)
ax1.set_ylim(len(fitted_ols) - 0.35, -0.65)
ax1.set_xlim(min(0, all_min_x) - 2.0, all_max_x + 15.5)
ax1.set_xlabel("OLS slope on citations/year (bootstrap violin & IQR boxplot)", fontsize=10)
ax1.set_title("Stability of active voice effect across controls", fontsize=11, fontweight="bold", loc="left")
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

# --- Panel (b): Negative Binomial IRR Violin + Embedded Boxplot ---
ax2.text(-0.16, 1.06, "(b)", transform=ax2.transAxes, fontsize=13, fontweight="bold", va="top")
ax2.axvline(1.0, color="gray", linestyle="--", linewidth=1.1, zorder=1)

irr_data = (
    ("Active voice\n(per +0.10)", "active_10", boot_irr_act, "#d62728"),
    ("Journal Impact Factor\n(per +1.0 JIF)", "jif", boot_irr_jif, "#2ca02c"),
)

for idx, (label, term, samp, col) in enumerate(irr_data):
    vp = ax2.violinplot((samp,), positions=(idx,), vert=False, widths=0.42, showmeans=False, showmedians=False, showextrema=False)
    for body in vp["bodies"]:
        body.set_facecolor(col)
        body.set_edgecolor(col)
        body.set_alpha(0.32)

    ax2.boxplot(
        (samp,), positions=(idx,), vert=False, widths=0.12,
        patch_artist=True, showfliers=False,
        boxprops=dict(facecolor=col, edgecolor="black", alpha=0.85),
        medianprops=dict(color="white", linewidth=1.5),
        whiskerprops=dict(color="black", linewidth=1.1),
        capprops=dict(color="black", linewidth=1.1),
        zorder=4
    )

    coef = nb_mod.params[term]
    ci_l, ci_h = nb_mod.conf_int().loc[term]
    irr = np.exp(coef)
    irr_l, irr_h = np.exp(ci_l), np.exp(ci_h)
    p = nb_mod.pvalues[term]

    ax2.text(
        irr, idx + 0.26,
        f"IRR={irr:.2f} [{irr_l:.2f}, {irr_h:.2f}]\np={p:.2e}",
        ha="center", va="top", fontsize=8.5, family="monospace",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="none", alpha=0.85), zorder=5
    )

ax2.set_yticks((0, 1))
ax2.set_yticklabels([lbl for lbl, _, _, _ in irr_data], fontsize=9.5)
ax2.set_ylim(1.65, -0.45)
ax2.set_xlim(0.84, 1.16)
ax2.set_xlabel("Incidence Rate Ratio (bootstrap violin & IQR boxplot)", fontsize=10)
ax2.set_title(f"Negative Binomial citation count model (n={len(nb_df)})", fontsize=11, fontweight="bold", loc="left")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

out = os.path.join(BASE, "figures", "fig4_multivariable_models_and_irr.png")
plt.savefig(out, dpi=300, bbox_inches="tight")
print(f"Wrote {out}")
