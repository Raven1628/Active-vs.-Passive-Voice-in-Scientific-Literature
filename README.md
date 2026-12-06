# Divergent Trajectories of Active Voice Across Six Academic Publishers (2005–2025) and Their Relationship with Citation Impact

Final dataset (`N = 5,444` primary research articles across `35` journals and `6` publishers), statistical summaries, publication figures (`Figures 1–5`, `Figures S1–S4`), supplementary tables (`Tables S1–S2`), EndNote reference library, and production analysis scripts.

## Repository Contents

```text
├── Combined_Data/
│   ├── analysis/
│   │   ├── master_combined.csv                  # Final deduplicated dataset (N = 5,444 articles)
│   │   ├── FULL_STATISTICAL_SUMMARY.txt         # Complete ANOVAs, variance partitioning, OLS & NB regressions
│   │   └── <Publisher>_STATISTICAL_SUMMARY.txt  # Per-publisher statistical summaries (6 publishers)
│   ├── figures/
│   │   ├── fig1_temporal_active_voice.png       # Figure 1
│   │   ├── fig2_active_voice_distributions.png  # Figure 2
│   │   ├── fig3_jif_normalized_citations.png    # Figure 3
│   │   ├── fig4_jif_and_citation_rates.png      # Figure 4
│   │   ├── fig5_variance_decomposition.png      # Figure 5
│   │   ├── figS1_passive_voice_temporal.png     # Figure S1
│   │   ├── figS2_journal_slopes_forest.png      # Figure S2
│   │   ├── figS3_all_journals_temporal_grid.png # Figure S3
│   │   └── figS4_all_journals_jif_normalized_grid.png # Figure S4
│   └── manuscript/
│       ├── Table_S1_Journal_Summary.csv         # Table S1 data (35 journals)
│       ├── Table_S2_Yearly_Summary.csv          # Table S2 data (2005–2025 cohorts)
│       ├── Table_S1_TNR.png                     # Table S1 (Times New Roman)
│       ├── Table_S2_TNR.png                     # Table S2 (Times New Roman)
│       └── active_voice_manuscript_references_with_tools.ris # EndNote RIS bibliography (16 entries)
└── scripts/
    ├── 01_data_collection_and_nlp/              # PDF text cleaning, spaCy parsing, OpenAlex citations, historical JIF merge
    │   ├── 01_extract_clean_text.py
    │   ├── 02_analyze_voice_spacy.py
    │   ├── 03_fetch_citations_openalex.py
    │   └── 04_merge_historical_jif.py
    ├── 02_combine_and_harmonize/                # Cross-publisher deduplication & harmonization (N = 5,444)
    │   └── 01_build_combined_master.py
    ├── 03_statistical_analysis/                 # ANOVAs, nested/REML variance partitioning, HC3 OLS & Negative Binomial models
    │   ├── 01_make_full_stats_summary.py
    │   └── 02_make_per_publisher_summaries.py
    └── 04_figures_and_tables/                   # Reproducible figure and supplementary table scripts
        ├── 01_make_fig1_temporal.py
        ├── 02_make_fig2_distributions.py
        ├── 03_make_fig3_jif_normalized.py
        ├── 04_make_fig4_jif_relationships.py
        ├── 05_make_fig5_variance_decomposition.py
        ├── 06_make_supp_figures_S1_S2.py
        ├── 07_make_supp_figure_S3_grid.py
        ├── 08_make_supp_figure_S4_jif_grid.py
        └── 09_make_supp_tables_S1_S2.py
```

## Key Results (`N = 5,444`)
- **Active voice predominates overall:** Mean active voice proportion = **0.6006** (`SD = 0.1702`, `median = 0.6250`), exceeding 50% in every sampled year (`2005–2025`) and every publisher.
- **Divergent 20-year publisher trajectories (`p = 3.19 × 10⁻⁹⁴`):** While the pooled linear slope across all articles is flat (`-0.00007 yr⁻¹`, `p = 0.821`), five publishers significantly increased active voice usage between 2005 and 2025 (**Elsevier**, **MDPI**, **Oxford University Press**, **Taylor & Francis**, and **Wiley**), whereas **Springer Nature** declined sharply (`-0.00924 yr⁻¹`, `p = 3.42 × 10⁻¹⁹`) after 2015.
- **Hierarchical variance partitioning:** **17.09%** of variance lies between publishers, **14.59%** lies between journals within publishers, and **68.32%** occurs between individual articles within the same journal.
- **Citation velocity & JIF normalization:** Once annualized citation rates are normalized by historical Journal Impact Factor (`citations yr⁻¹ ÷ JIF`), the corpus-wide association between active voice and citations vanishes (`slope = -0.7258`, `R² = 0.0004`, `p = 0.150`).
