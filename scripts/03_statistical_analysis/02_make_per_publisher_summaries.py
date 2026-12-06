import os
import re
from datetime import datetime
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
ANALYSIS_DIR = os.path.join(BASE, "analysis")
os.makedirs(ANALYSIS_DIR, exist_ok=True)

CSV_PATH = os.path.join(ANALYSIS_DIR, "master_combined.csv")
df_all = pd.read_csv(CSV_PATH)
df_all["year"] = pd.to_numeric(df_all["year"], errors="coerce").astype(int)
df_all["active_ratio"] = pd.to_numeric(df_all["active_ratio"], errors="coerce")
if "passive_ratio" not in df_all.columns:
    df_all["passive_ratio"] = 1.0 - df_all["active_ratio"]
df_all["citations_per_year"] = pd.to_numeric(df_all.get("citations_per_year"), errors="coerce")
df_all["citations_total"] = pd.to_numeric(df_all.get("citations_total"), errors="coerce")
df_all["jif"] = pd.to_numeric(df_all.get("jif"), errors="coerce")
if "years_since" not in df_all.columns:
    df_all["years_since"] = (2026 - df_all["year"]).clip(lower=1)
df_all["cites_norm"] = df_all["citations_per_year"] / df_all["jif"].where(df_all["jif"] > 0)

def safe_filename(pub_name):
    clean = re.sub(r"[^A-Za-z0-9]+", "_", pub_name).strip("_")
    return f"{clean}_STATISTICAL_SUMMARY.txt"

for pub, df in df_all.groupby("publisher"):
    df = df.copy()
    out = list()
    def add(line=""):
        out.append(str(line))

    add("==============================================================================")
    add(f"STATISTICAL SUMMARY — {pub}")
    add("==============================================================================")
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    add(f"Publisher: {pub}")
    add(f"Source:    {CSV_PATH}")

    # 1. SAMPLE DESCRIPTION
    add("==============================================================================")
    add("1. SAMPLE DESCRIPTION")
    add("==============================================================================")
    add(f"N papers (analysis sample):       {len(df)}")
    add(f"Journals:                         {df['journal'].nunique()}")
    add(f"Years:                            {sorted(df['year'].unique().tolist())}")
    add("")
    add("Papers by journal:")
    for j, cnt in df["journal"].value_counts().sort_index().items():
        add(f"  {j:38s} {cnt:5d}")
    add("")
    add("Papers by journal × year:")
    add(pd.crosstab(df["journal"], df["year"], margins=True).to_string())

    # 2. DESCRIPTIVE STATISTICS
    add("==============================================================================")
    add("2. DESCRIPTIVE STATISTICS")
    add("==============================================================================")
    for col, label in (
        ("active_ratio", "Active voice score "),
        ("passive_ratio", "Passive voice score"),
        ("citations_per_year", "Citations per year "),
        ("cites_norm", "JIF-norm cites/yr  "),
    ):
        s = df[col].dropna()
        if len(s) > 0:
            add(f"{label}:  mean={s.mean():.4f}  SD={s.std():.4f}  median={s.median():.4f}  min={s.min():.4f}  max={s.max():.4f}")

    # 3. WITHIN-PUBLISHER JOURNAL & YEAR ANOVAs
    add("==============================================================================")
    add("3. WITHIN-PUBLISHER ANOVAs (Across Subsequent Journals & Years)")
    add("==============================================================================")
    j_groups = [g["active_ratio"].values for _, g in df.groupby("journal")]
    if len(j_groups) > 1:
        f_j, p_j = stats.f_oneway(*j_groups)
        add(f"One-way ANOVA (active_ratio ~ journal): F({len(j_groups)-1}, {len(df)-len(j_groups)}) = {f_j:.4f},  p = {p_j:.3e}")

    yr_groups = [g["active_ratio"].values for _, g in df.groupby("year")]
    if len(yr_groups) > 1:
        f_yr, p_yr = stats.f_oneway(*yr_groups)
        add(f"One-way ANOVA (active_ratio ~ year):    F({len(yr_groups)-1}, {len(df)-len(yr_groups)}) = {f_yr:.4f},  p = {p_yr:.3e}")

    if df["journal"].nunique() > 1 and df["year"].nunique() > 1:
        df["year_c"] = df["year"].astype(str)
        tw_mod = smf.ols("active_ratio ~ C(journal) * C(year_c)", data=df).fit()
        add("")
        add("Two-Way ANOVA (journal × year):")
        add(sm.stats.anova_lm(tw_mod, typ=2).to_string())

    # 4. PER-JOURNAL TEMPORAL TRENDS
    add("==============================================================================")
    add("4. PER-JOURNAL TEMPORAL TRENDS (active_ratio ~ year)")
    add("==============================================================================")
    add(f"{'Journal':38s} {'n':>5s} {'slope':>10s} {'SE':>10s} {'R2':>8s} {'p':>12s}")
    add("-" * 86)
    for j, sub in df.groupby("journal"):
        if len(sub) >= 3 and sub["year"].nunique() > 1:
            r = stats.linregress(sub["year"], sub["active_ratio"])
            add(f"{j:38s} {len(sub):5d} {r.slope:+10.5f} {r.stderr:10.5f} {r.rvalue**2:8.4f} {r.pvalue:12.3e}")
    r_pub = stats.linregress(df["year"], df["active_ratio"])
    add("-" * 86)
    add(f"{f'{pub} (Overall)':38s} {len(df):5d} {r_pub.slope:+10.5f} {r_pub.stderr:10.5f} {r_pub.rvalue**2:8.4f} {r_pub.pvalue:12.3e}")

    # 5. MULTIVARIABLE OLS REGRESSIONS (HC3 ROBUST SE)
    add("==============================================================================")
    add("5. MULTIVARIABLE OLS REGRESSIONS (DV = citations_per_year, HC3 Robust SE)")
    add("==============================================================================")
    reg_df = df.dropna(subset=["active_ratio", "citations_per_year", "jif", "year", "journal"]).copy()
    models = [
        ("Model 1: active_ratio only", "citations_per_year ~ active_ratio"),
        ("Model 2: + Journal Impact Factor", "citations_per_year ~ active_ratio + jif"),
        ("Model 3: + publication year", "citations_per_year ~ active_ratio + jif + year"),
    ]
    if reg_df["journal"].nunique() > 1:
        models.append(("Model 4: + journal fixed effects", "citations_per_year ~ active_ratio + jif + year + C(journal)"))

    for title, formula in models:
        m_ols = smf.ols(formula, data=reg_df).fit()
        m_hc3 = smf.ols(formula, data=reg_df).fit(cov_type="HC3")
        ci_l, ci_h = m_hc3.conf_int().loc["active_ratio"]
        add(f"--- {title} (N={int(m_hc3.nobs)}, R²={m_hc3.rsquared:.4f}) ---")
        add(f"  OLS: b={m_ols.params['active_ratio']:+8.4f}  SE={m_ols.bse['active_ratio']:.4f}  p={m_ols.pvalues['active_ratio']:.3e}")
        add(f"  HC3: b={m_hc3.params['active_ratio']:+8.4f}  SE={m_hc3.bse['active_ratio']:.4f}  95% CI [{ci_l:+.4f}, {ci_h:+.4f}]  p={m_hc3.pvalues['active_ratio']:.3e}")

    # 6. NEGATIVE BINOMIAL & JIF-NORMALIZED OUTCOMES
    add("==============================================================================")
    add("6. NEGATIVE BINOMIAL & JIF-NORMALIZED OUTCOMES")
    add("==============================================================================")
    nb_df = reg_df[reg_df["citations_total"] >= 1].copy()
    if len(nb_df) >= 10:
        nb_df["active_10"] = nb_df["active_ratio"] * 10.0
        nb_df["log_offset"] = np.log(nb_df["years_since"].clip(lower=1))
        nb_m = smf.glm(
            "citations_total ~ active_10 + jif",
            data=nb_df,
            family=sm.families.NegativeBinomial(alpha=1.0),
            offset=nb_df["log_offset"],
        ).fit()
        c_act = nb_m.params["active_10"]
        ci_a0, ci_a1 = nb_m.conf_int().loc["active_10"]
        c_jif = nb_m.params["jif"]
        ci_j0, ci_j1 = nb_m.conf_int().loc["jif"]
        add(f"Negative Binomial (N={len(nb_df)} papers with >=1 citation):")
        add(f"  Active voice (per +0.10): IRR = {np.exp(c_act):.4f}  95% CI [{np.exp(ci_a0):.4f}, {np.exp(ci_a1):.4f}]  p = {nb_m.pvalues['active_10']:.3e}")
        add(f"  JIF (per +1.0):           IRR = {np.exp(c_jif):.4f}  95% CI [{np.exp(ci_j0):.4f}, {np.exp(ci_j1):.4f}]  p = {nb_m.pvalues['jif']:.3e}")

    norm_df = reg_df[reg_df["jif"] > 0].copy()
    if len(norm_df) >= 3:
        rn = stats.linregress(norm_df["active_ratio"], norm_df["cites_norm"])
        add("")
        add(f"JIF-Normalized Citations (cites/yr / JIF ~ active_ratio, n={len(norm_df)}):")
        add(f"  b = {rn.slope:+.4f}  SE = {rn.stderr:.4f}  R² = {rn.rvalue**2:.4f}  p = {rn.pvalue:.3e}")

    # 7. BY-JOURNAL & BY-YEAR DESCRIPTIVE SUMMARIES
    add("==============================================================================")
    add("7. SUBSEQUENT JOURNALS DESCRIPTIVE SUMMARY (Active Voice)")
    add("==============================================================================")
    add(f"{'Journal':38s} {'JIF':>7s} {'n':>5s} {'mean':>8s} {'SD':>8s} {'95% CI':>20s}")
    add("-" * 90)
    for j, sub in df.groupby("journal"):
        m = sub["active_ratio"].mean()
        sd = sub["active_ratio"].std()
        sem = sub["active_ratio"].sem()
        jif_s = sub["jif"].dropna()
        jif_str = f"{jif_s.iloc[0]:7.2f}" if len(jif_s) > 0 else "    N/A"
        add(f"{j:38s} {jif_str} {len(sub):5d} {m:8.4f} {sd:8.4f}   [{m - 1.96*sem:.4f}, {m + 1.96*sem:.4f}]")

    add("")
    add("Year-by-Year Descriptive Summary:")
    add(f"  {'year':>4s} {'n':>5s} {'mean_active':>12s} {'SD':>8s} {'mean_cites/yr':>14s} {'SD':>9s}")
    add("  " + "-" * 56)
    for yr, sub in df.groupby("year"):
        add(f"  {yr:4d} {len(sub):5d} {sub['active_ratio'].mean():12.4f} {sub['active_ratio'].std():8.4f} {sub['citations_per_year'].mean():14.4f} {sub['citations_per_year'].std():9.4f}")

    add("==============================================================================")
    add(f"END OF STATISTICAL SUMMARY — {pub}")
    add("==============================================================================")

    report = "\n".join(out) + "\n"
    out_file = os.path.join(ANALYSIS_DIR, safe_filename(pub))
    with open(out_file, "w") as f:
        f.write(report)

    print(report)
    print(f"--> Saved to: {out_file}\n")
