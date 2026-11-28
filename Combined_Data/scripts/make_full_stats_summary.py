import os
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
OUT_TXT = os.path.join(ANALYSIS_DIR, "FULL_STATISTICAL_SUMMARY.txt")

df = pd.read_csv(CSV_PATH)
df["year"] = pd.to_numeric(df["year"], errors="coerce").astype(int)
df["active_ratio"] = pd.to_numeric(df["active_ratio"], errors="coerce")
if "passive_ratio" not in df.columns:
    df["passive_ratio"] = 1.0 - df["active_ratio"]
df["citations_per_year"] = pd.to_numeric(df.get("citations_per_year"), errors="coerce")
df["citations_total"] = pd.to_numeric(df.get("citations_total"), errors="coerce")
df["jif"] = pd.to_numeric(df.get("jif"), errors="coerce")
if "years_since" not in df.columns:
    df["years_since"] = (2026 - df["year"]).clip(lower=1)
df["cites_norm"] = df["citations_per_year"] / df["jif"].where(df["jif"] > 0)

out = list()
def add(line=""):
    out.append(str(line))

add("==============================================================================")
add("FULL STATISTICAL SUMMARY — Combined Cross-Publisher Dataset")
add("==============================================================================")
add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
add(f"Source:    {CSV_PATH}")

# 1. SAMPLE DESCRIPTION
add("==============================================================================")
add("1. SAMPLE DESCRIPTION")
add("==============================================================================")
add(f"N papers (analysis sample):       {len(df)}")
add(f"Publishers:                       {df['publisher'].nunique()}")
add(f"Journals:                         {df['journal'].nunique()}")
add(f"Years:                            {sorted(df['year'].unique().tolist())}")
add("")
add("Papers by publisher:")
for pub, cnt in df["publisher"].value_counts().sort_index().items():
    add(f"  {pub:30s} {cnt:5d}")
add("")
add("Papers by publisher × year:")
add(pd.crosstab(df["publisher"], df["year"], margins=True).to_string())
add("")
add("Papers by year:")
for yr, cnt in df["year"].value_counts().sort_index().items():
    add(f"  {yr}   {cnt:5d}")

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
    add(f"{label}:  mean={s.mean():.4f}  SD={s.std():.4f}  median={s.median():.4f}  min={s.min():.4f}  max={s.max():.4f}")

# 3. ONE-WAY ANOVAs & VARIANCE DECOMPOSITION
add("==============================================================================")
add("3. BETWEEN-PUBLISHER & BETWEEN-JOURNAL ANOVAs")
add("==============================================================================")
pub_groups = [g["active_ratio"].values for _, g in df.groupby("publisher")]
f_pub, p_pub = stats.f_oneway(*pub_groups)
add(f"One-way ANOVA (active_ratio ~ publisher): F({len(pub_groups)-1}, {len(df)-len(pub_groups)}) = {f_pub:.4f},  p = {p_pub:.3e}")

j_groups = [g["active_ratio"].values for _, g in df.groupby("journal")]
f_j, p_j = stats.f_oneway(*j_groups)
add(f"One-way ANOVA (active_ratio ~ journal):   F({len(j_groups)-1}, {len(df)-len(j_groups)}) = {f_j:.4f},  p = {p_j:.3e}")

df["pub_journal"] = df["publisher"] + "::" + df["journal"]
ols_seq = smf.ols("active_ratio ~ C(publisher) + C(pub_journal)", data=df).fit()
anova_t1 = sm.stats.anova_lm(ols_seq, typ=1)
ss_tot = anova_t1["sum_sq"].sum()
add("")
add("Nested Variance Partitioning (Type I SS Eta-Squared):")
add(f"  Between-Publisher share:              {100*anova_t1.loc['C(publisher)', 'sum_sq']/ss_tot:5.2f}%")
add(f"  Within-Publisher (Journal) share:     {100*anova_t1.loc['C(pub_journal)', 'sum_sq']/ss_tot:5.2f}%")
add(f"  Within-Journal (Paper) residual:      {100*anova_t1.loc['Residual', 'sum_sq']/ss_tot:5.2f}%")

# 4. BETWEEN-YEAR ANOVA
add("==============================================================================")
add("4. BETWEEN-YEAR ANOVA")
add("==============================================================================")
yr_groups = [g["active_ratio"].values for _, g in df.groupby("year")]
f_yr, p_yr = stats.f_oneway(*yr_groups)
add(f"One-way ANOVA (active_ratio ~ year):      F({len(yr_groups)-1}, {len(df)-len(yr_groups)}) = {f_yr:.4f},  p = {p_yr:.3e}")

# 5. TWO-WAY ANOVA (publisher × year)
add("==============================================================================")
add("5. TWO-WAY ANOVA (publisher × year)")
add("==============================================================================")
df["year_c"] = df["year"].astype(str)
tw_mod = smf.ols("active_ratio ~ C(publisher) * C(year_c)", data=df).fit()
add(sm.stats.anova_lm(tw_mod, typ=2).to_string())

# 6. TEMPORAL TRENDS (BY PUBLISHER & BY JOURNAL)
add("==============================================================================")
add("6. TEMPORAL TRENDS (active_ratio ~ year)")
add("==============================================================================")
add(f"{'Publisher':28s} {'n':>5s} {'slope':>10s} {'SE':>10s} {'R2':>8s} {'p':>12s}")
add("-" * 78)
for pub, sub in df.groupby("publisher"):
    r = stats.linregress(sub["year"], sub["active_ratio"])
    add(f"{pub:28s} {len(sub):5d} {r.slope:+10.5f} {r.stderr:10.5f} {r.rvalue**2:8.4f} {r.pvalue:12.3e}")
r_all = stats.linregress(df["year"], df["active_ratio"])
add("-" * 78)
add(f"{'Sample-wide':28s} {len(df):5d} {r_all.slope:+10.5f} {r_all.stderr:10.5f} {r_all.rvalue**2:8.4f} {r_all.pvalue:12.3e}")

add("")
add(f"{'Journal':36s} {'Publisher':24s} {'n':>4s} {'slope':>9s} {'SE':>9s} {'p':>11s}")
add("-" * 98)
for (pub, journal), sub in df.groupby(["publisher", "journal"]):
    r = stats.linregress(sub["year"], sub["active_ratio"])
    add(f"{journal:36s} {pub:24s} {len(sub):4d} {r.slope:+9.5f} {r.stderr:9.5f} {r.pvalue:11.3e}")

# 7. PRIMARY REGRESSIONS (OLS & HC3 ROBUST SE)
add("==============================================================================")
add("7. MULTIVARIABLE OLS REGRESSIONS (DV = citations_per_year, HC3 Robust SE)")
add("==============================================================================")
reg_df = df.dropna(subset=["active_ratio", "citations_per_year", "jif", "year", "publisher", "journal"]).copy()

models = (
    ("Model 1: active_ratio only", "citations_per_year ~ active_ratio"),
    ("Model 2: + Journal Impact Factor", "citations_per_year ~ active_ratio + jif"),
    ("Model 3: + publication year", "citations_per_year ~ active_ratio + jif + year"),
    ("Model 4: + publisher fixed effects", "citations_per_year ~ active_ratio + jif + year + C(publisher)"),
    ("Model 5: + journal fixed effects", "citations_per_year ~ active_ratio + jif + year + C(journal)"),
)

for title, formula in models:
    m_ols = smf.ols(formula, data=reg_df).fit()
    m_hc3 = smf.ols(formula, data=reg_df).fit(cov_type="HC3")
    ci_l, ci_h = m_hc3.conf_int().loc["active_ratio"]
    add(f"--- {title} (N={int(m_hc3.nobs)}, R²={m_hc3.rsquared:.4f}) ---")
    add(f"  OLS: b={m_ols.params['active_ratio']:+8.4f}  SE={m_ols.bse['active_ratio']:.4f}  p={m_ols.pvalues['active_ratio']:.3e}")
    add(f"  HC3: b={m_hc3.params['active_ratio']:+8.4f}  SE={m_hc3.bse['active_ratio']:.4f}  95% CI [{ci_l:+.4f}, {ci_h:+.4f}]  p={m_hc3.pvalues['active_ratio']:.3e}")
    if "jif" in m_hc3.params:
        add(f"  JIF: b={m_hc3.params['jif']:+8.4f}  SE={m_hc3.bse['jif']:.4f}  p={m_hc3.pvalues['jif']:.3e}")

# 8. NEGATIVE BINOMIAL REGRESSION
add("==============================================================================")
add("8. NEGATIVE BINOMIAL REGRESSION (DV = citations_total, offset = log(years_since))")
add("==============================================================================")
nb_df = reg_df[reg_df["citations_total"] >= 1].copy()
nb_df["active_10"] = nb_df["active_ratio"] * 10.0
nb_df["log_offset"] = np.log(nb_df["years_since"].clip(lower=1))

for label, rhs in (
    ("NB Model A (active_10 + jif)", "active_10 + jif"),
    ("NB Model B (+ Publisher FE)", "active_10 + jif + C(publisher)"),
    ("NB Model C (+ Journal FE)", "active_10 + jif + C(journal)"),
):
    nb_m = smf.glm(
        f"citations_total ~ {rhs}",
        data=nb_df,
        family=sm.families.NegativeBinomial(alpha=1.0),
        offset=nb_df["log_offset"],
    ).fit()
    c_act = nb_m.params["active_10"]
    ci_a0, ci_a1 = nb_m.conf_int().loc["active_10"]
    c_jif = nb_m.params["jif"]
    ci_j0, ci_j1 = nb_m.conf_int().loc["jif"]
    add(f"--- {label} (N={len(nb_df)}) ---")
    add(f"  Active voice (per +0.10): IRR = {np.exp(c_act):.4f}  95% CI [{np.exp(ci_a0):.4f}, {np.exp(ci_a1):.4f}]  p = {nb_m.pvalues['active_10']:.3e}")
    add(f"  JIF (per +1.0):           IRR = {np.exp(c_jif):.4f}  95% CI [{np.exp(ci_j0):.4f}, {np.exp(ci_j1):.4f}]  p = {nb_m.pvalues['jif']:.3e}")

# 9. JIF-NORMALIZED OUTCOME
add("==============================================================================")
add("9. JIF-NORMALIZED CITATION OUTCOME (citations_per_year / JIF ~ active_ratio)")
add("==============================================================================")
norm_df = reg_df[reg_df["jif"] > 0].copy()
r_norm = stats.linregress(norm_df["active_ratio"], norm_df["cites_norm"])
add(f"Overall (n={len(norm_df)}): b = {r_norm.slope:+.4f}  SE = {r_norm.stderr:.4f}  R² = {r_norm.rvalue**2:.4f}  p = {r_norm.pvalue:.3e}")
add("")
for pub, sub in norm_df.groupby("publisher"):
    rn = stats.linregress(sub["active_ratio"], sub["cites_norm"])
    add(f"  {pub:28s} (n={len(sub):4d}): b = {rn.slope:+.4f}  SE = {rn.stderr:.4f}  R² = {rn.rvalue**2:.4f}  p = {rn.pvalue:.3e}")

# 10. BY-PUBLISHER & BY-JOURNAL DESCRIPTIVE SUMMARY
add("==============================================================================")
add("10. BY-PUBLISHER & BY-JOURNAL DESCRIPTIVE SUMMARY (Active Voice)")
add("==============================================================================")
add(f"{'Publisher':28s} {'n':>5s} {'mean':>8s} {'SD':>8s} {'95% CI':>20s}")
add("-" * 74)
for pub, sub in df.groupby("publisher"):
    m = sub["active_ratio"].mean()
    sd = sub["active_ratio"].std()
    sem = sub["active_ratio"].sem()
    add(f"{pub:28s} {len(sub):5d} {m:8.4f} {sd:8.4f}   [{m - 1.96*sem:.4f}, {m + 1.96*sem:.4f}]")

add("")
add("By Journal (grouped by Publisher):")
for pub, pub_sub in df.groupby("publisher"):
    add(f"\n  [{pub}]")
    add(f"  {'Journal':36s} {'n':>5s} {'mean':>8s} {'SD':>8s} {'95% CI':>20s}")
    add("  " + "-" * 80)
    for journal, sub in pub_sub.groupby("journal"):
        m = sub["active_ratio"].mean()
        sd = sub["active_ratio"].std()
        sem = sub["active_ratio"].sem()
        add(f"  {journal:36s} {len(sub):5d} {m:8.4f} {sd:8.4f}   [{m - 1.96*sem:.4f}, {m + 1.96*sem:.4f}]")

# 11. YEAR-BY-YEAR DESCRIPTIVE SUMMARY
add("==============================================================================")
add("11. YEAR-BY-YEAR DESCRIPTIVE SUMMARY")
add("==============================================================================")
add(f"  {'year':>4s} {'n':>5s} {'mean_active':>12s} {'SD':>8s} {'mean_cites/yr':>14s} {'SD':>9s}")
add("-" * 58)
for yr, sub in df.groupby("year"):
    add(f"  {yr:4d} {len(sub):5d} {sub['active_ratio'].mean():12.4f} {sub['active_ratio'].std():8.4f} {sub['citations_per_year'].mean():14.4f} {sub['citations_per_year'].std():9.4f}")

add("==============================================================================")
add("END OF FULL STATISTICAL SUMMARY")
add("==============================================================================")

report = "\n".join(out) + "\n"
with open(OUT_TXT, "w") as f:
    f.write(report)

print(report)
print(f"Saved full summary to: {OUT_TXT}")
