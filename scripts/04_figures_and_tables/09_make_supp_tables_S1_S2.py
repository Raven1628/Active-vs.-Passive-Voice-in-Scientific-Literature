import os
from datetime import datetime
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

BASE = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project/Combined_Data"
MAN = os.path.join(BASE, "manuscript")
os.makedirs(MAN, exist_ok=True)

df = pd.read_csv(os.path.join(BASE, "analysis", "master_combined.csv"))

# Table S1: Publisher & Journal Descriptive + Temporal Trend Summary
rows_t1 = list()
for (pub, journal), sub in df.groupby(["publisher", "journal"]):
    res = stats.linregress(sub["year"], sub["active_ratio"])
    jif_series = sub["jif"].dropna()
    jif_val = float(jif_series.iloc[0]) if len(jif_series) > 0 else np.nan
    rows_t1.append({
        "Publisher": pub,
        "Journal": journal.replace("_", " "),
        "N": len(sub),
        "JIF": round(jif_val, 2) if pd.notna(jif_val) else np.nan,
        "Mean_Active": round(sub["active_ratio"].mean(), 4),
        "SD_Active": round(sub["active_ratio"].std(), 4),
        "Mean_Cites_Yr": round(sub["citations_per_year"].mean(), 2),
        "Slope_Per_Yr": round(res.slope, 5),
        "SE_Slope": round(res.stderr, 5),
        "P_Value": f"{res.pvalue:.3e}",
    })

t1 = pd.DataFrame(rows_t1).sort_values(["Publisher", "Journal"])
t1.to_csv(os.path.join(MAN, "Table_S1_Journal_Summary.csv"), index=False)

# Table S2: Year-by-Year Summary
t2 = df.groupby("year", as_index=False).agg(
    N=("active_ratio", "count"),
    Mean_Active=("active_ratio", "mean"),
    SD_Active=("active_ratio", "std"),
    Mean_Cites_Yr=("citations_per_year", "mean"),
    SD_Cites_Yr=("citations_per_year", "std"),
    Mean_Cites_Norm=("cites_norm", "mean"),
)
t2.to_csv(os.path.join(MAN, "Table_S2_Yearly_Summary.csv"), index=False)

# Table S3: Multivariable OLS Models (HC3 Robust SE)
reg_df = df.dropna(subset=["active_ratio", "citations_per_year", "jif", "year", "publisher", "journal"]).copy()
m1 = smf.ols("citations_per_year ~ active_ratio", data=reg_df).fit(cov_type="HC3")
m2 = smf.ols("citations_per_year ~ active_ratio + jif", data=reg_df).fit(cov_type="HC3")
m3 = smf.ols("citations_per_year ~ active_ratio + jif + year", data=reg_df).fit(cov_type="HC3")
m4 = smf.ols("citations_per_year ~ active_ratio + jif + year + C(publisher)", data=reg_df).fit(cov_type="HC3")
m5 = smf.ols("citations_per_year ~ active_ratio + jif + year + C(journal)", data=reg_df).fit(cov_type="HC3")

model_rows = list()
for name, m in (
    ("Model 1: Bivariate", m1),
    ("Model 2: + JIF", m2),
    ("Model 3: + Publication Year", m3),
    ("Model 4: + Publisher Fixed Effects", m4),
    ("Model 5: + Journal Fixed Effects", m5),
):
    ci_l, ci_h = m.conf_int().loc["active_ratio"]
    model_rows.append({
        "Model": name,
        "N": int(m.nobs),
        "Active_Voice_Coef": round(m.params["active_ratio"], 4),
        "HC3_SE": round(m.bse["active_ratio"], 4),
        "CI_95_Low": round(ci_l, 4),
        "CI_95_High": round(ci_h, 4),
        "P_Value": f"{m.pvalues['active_ratio']:.3e}",
        "R2": round(m.rsquared, 4),
    })

t3 = pd.DataFrame(model_rows)
t3.to_csv(os.path.join(MAN, "Table_S3_Regression_Models.csv"), index=False)

# Negative Binomial Count Model
nb_df = reg_df[reg_df["citations_total"] >= 1].copy()
nb_df["active_10"] = nb_df["active_ratio"] * 10.0
nb_df["log_offset"] = np.log(nb_df["years_since"].clip(lower=1))
nb_mod = smf.glm(
    "citations_total ~ active_10 + jif + C(publisher)",
    data=nb_df,
    family=sm.families.NegativeBinomial(alpha=1.0),
    offset=nb_df["log_offset"]
).fit()

res_all_time = stats.linregress(df["year"], df["active_ratio"])
norm_df = reg_df[reg_df["jif"] > 0].copy()
res_norm = stats.linregress(norm_df["active_ratio"], norm_df["cites_norm"])

pub_groups = [g["active_ratio"].values for _, g in df.groupby("publisher")]
f_pub, p_pub = stats.f_oneway(*pub_groups)

j_groups = [g["active_ratio"].values for _, g in df.groupby("journal")]
f_j, p_j = stats.f_oneway(*j_groups)

summary_txt = f"""==============================================================================
COMBINED CROSS-PUBLISHER STATISTICAL SUMMARY
==============================================================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
Source:    {os.path.join(BASE, 'analysis', 'master_combined.csv')}
==============================================================================
1. SAMPLE OVERVIEW
==============================================================================
Total papers:       {len(df)}
Publishers:         {df['publisher'].nunique()} ({', '.join(sorted(df['publisher'].unique()))})
Journals:           {df['journal'].nunique()}
Years:              {sorted(df['year'].unique().tolist())}

Papers by Publisher x Year:
{pd.crosstab(df['publisher'], df['year'], margins=True).to_string()}

==============================================================================
2. OVERALL DESCRIPTIVES & TEMPORAL TREND
==============================================================================
Active voice score:   mean = {df['active_ratio'].mean():.4f}, SD = {df['active_ratio'].std():.4f}, median = {df['active_ratio'].median():.4f}
Citations per year:   mean = {df['citations_per_year'].mean():.4f}, SD = {df['citations_per_year'].std():.4f}, median = {df['citations_per_year'].median():.4f}
Sample-wide OLS trend (active_ratio ~ year):
  b = {res_all_time.slope:+.5f}/year, SE = {res_all_time.stderr:.5f}, R2 = {res_all_time.rvalue**2:.4f}, p = {res_all_time.pvalue:.3e}

Between-Publisher ANOVA: F({df['publisher'].nunique()-1}, {len(df)-df['publisher'].nunique()}) = {f_pub:.2f}, p = {p_pub:.3e}
Between-Journal ANOVA:   F({df['journal'].nunique()-1}, {len(df)-df['journal'].nunique()}) = {f_j:.2f}, p = {p_j:.3e}

==============================================================================
3. MULTIVARIABLE OLS REGRESSION (HC3 ROBUST SE, DV = citations_per_year)
==============================================================================
{t3.to_string(index=False)}

==============================================================================
4. JIF-NORMALIZED CITATION OUTCOME (citations/year / JIF ~ active_ratio)
==============================================================================
N = {len(norm_df)} papers (JIF > 0)
b = {res_norm.slope:+.4f}, SE = {res_norm.stderr:.4f}, R2 = {res_norm.rvalue**2:.4f}, p = {res_norm.pvalue:.3e}

==============================================================================
5. NEGATIVE BINOMIAL COUNT MODEL (offset = log(years_since), + Publisher FE)
==============================================================================
N (citations >= 1) = {len(nb_df)}
Active voice (+0.10): IRR = {np.exp(nb_mod.params['active_10']):.4f}, 95% CI [{np.exp(nb_mod.conf_int().loc['active_10', 0]):.4f}, {np.exp(nb_mod.conf_int().loc['active_10', 1]):.4f}], p = {nb_mod.pvalues['active_10']:.3e}
JIF (+1.0):           IRR = {np.exp(nb_mod.params['jif']):.4f}, 95% CI [{np.exp(nb_mod.conf_int().loc['jif', 0]):.4f}, {np.exp(nb_mod.conf_int().loc['jif', 1]):.4f}], p = {nb_mod.pvalues['jif']:.3e}
==============================================================================
"""

out_sum = os.path.join(MAN, "COMBINED_STATS_SUMMARY.txt")
with open(out_sum, "w") as f:
    f.write(summary_txt)
print(summary_txt)
print(f"Saved tables and summary to {MAN}/")
