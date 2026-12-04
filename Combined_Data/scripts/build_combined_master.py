import os
import pandas as pd

ROOT = "/Users/reganwhite/Desktop/Scientific_Writing/Class_Project"
OUT_DIR = os.path.join(ROOT, "Combined_Data", "analysis")
os.makedirs(OUT_DIR, exist_ok=True)

SOURCES = (
    ("Wiley", os.path.join(ROOT, "analysis", "master_with_jif_analyzed.csv")),
    ("Elsevier", os.path.join(ROOT, "users", "Corinne", "analysis", "master_with_jif_analyzed.csv")),
    ("Nature / Springer", os.path.join(ROOT, "users", "Maryam", "analysis", "master_with_jif_analyzed.csv")),
    ("Oxford University Press", os.path.join(ROOT, "users", "Tina", "analysis", "master_with_jif_analyzed.csv")),
    ("MDPI", os.path.join(ROOT, "users", "Gracie", "analysis", "master_with_jif_analyzed.csv")),
    ("Taylor & Francis", os.path.join(ROOT, "users", "Emma", "analysis", "master_with_jif_analyzed.csv")),
)

TARGET_YEARS = (2005, 2010, 2015, 2020, 2025)
frames = list()

for pub, path in SOURCES:
    if os.path.exists(path) and os.path.getsize(path) > 0:
        df = pd.read_csv(path)
        if "active_ratio" not in df.columns and "active_voice_ratio" in df.columns:
            df["active_ratio"] = df["active_voice_ratio"]
        df["publisher"] = pub
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df["jif"] = pd.to_numeric(df.get("jif"), errors="coerce")
        df["citations_per_year"] = pd.to_numeric(df.get("citations_per_year"), errors="coerce")
        df["citations_total"] = pd.to_numeric(df.get("citations_total"), errors="coerce")
        df = df[df["year"].isin(TARGET_YEARS)].dropna(subset=["active_ratio"]).copy()
        df["year"] = df["year"].astype(int)
        if "years_since" not in df.columns:
            df["years_since"] = (2026 - df["year"]).clip(lower=1)
        df["cites_norm"] = df["citations_per_year"] / df["jif"].where(df["jif"] > 0)
        frames.append(df)

if not frames:
    raise RuntimeError("No analyzed publisher CSVs found.")

master = pd.concat(frames, ignore_index=True)

df["norm_doi"] = (
    df["paper_id"]
    .astype(str)
    .str.strip()
    .str.lower()
    .str.replace(":", "/", regex=False)
    .str.replace("_", "/", n=1, regex=False)
)
before_dedup = len(df)
df = df.drop_duplicates(subset=["norm_doi"], keep="first").drop(columns=["norm_doi"]).reset_index(drop=True)
if before_dedup != len(df):
    print(f"Removed {before_dedup - len(df)} duplicate DOI rows.")

out_csv = os.path.join(OUT_DIR, "master_combined.csv")

# DEDUP_PATCH_APPLIED
df["norm_doi"] = (
    df["paper_id"]
    .astype(str)
    .str.strip()
    .str.lower()
    .str.replace(":", "/", regex=False)
    .str.replace("_", "/", n=1, regex=False)
)
before_dedup = len(df)
df = df.drop_duplicates(subset=["norm_doi"], keep="first").drop(columns=["norm_doi"]).reset_index(drop=True)
if before_dedup != len(df):
    print(f"Removed {before_dedup - len(df)} duplicate DOI rows.")

master.to_csv(out_csv, index=False)
print(f"Saved {len(master)} combined papers across {master['publisher'].nunique()} publishers ({master['journal'].nunique()} journals)")
print(pd.crosstab(master["publisher"], master["year"], margins=True))
