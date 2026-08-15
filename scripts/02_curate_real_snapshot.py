"""
02_curate_real_snapshot.py
---------------------------------
Data Curation pipeline for the REAL, collected OWID COVID-19 latest-snapshot
dataset (owid_real_snapshot.csv - 247 rows x 67 columns, fetched live from
Our World in Data's GitHub-hosted feed).

This replaces the earlier synthetic 12-country monthly demonstration panel.
Because this file is a single-point-in-time, cross-sectional snapshot (one
row per country/region, not a time series), the curation and analysis
approach is adapted accordingly:

  1. Acquisition        - load the real collected CSV
  2. Entity separation   - split true countries from OWID aggregate
                            regions/income-groups (structural cleaning)
  3. Column-level quality - identify and drop columns that are entirely
                            empty in this snapshot; document why
  4. Row-level validity   - flag countries with implausible all-zero
                            case/death figures (real reporting artifacts,
                            not fabricated)
  5. Derived metrics      - compute case-fatality rate (not provided
                            directly by the source)
  6. Data-quality scoring - completeness by indicator group
  7. Storage              - curated CSV + SQLite
"""

import sqlite3
import numpy as np
import pandas as pd

DATA = "/home/claude/covid_project/data"
DB_PATH = "/home/claude/covid_project/db/covid_curated.sqlite"

# ---------------------------------------------------------------------------
# 1. ACQUISITION
# ---------------------------------------------------------------------------
raw = pd.read_csv(f"{DATA}/owid_real_snapshot.csv")
quality_log = {"raw_rows_total": len(raw), "raw_columns_total": raw.shape[1]}

# ---------------------------------------------------------------------------
# 2. ENTITY SEPARATION
# OWID mixes true countries with aggregate rows (continents, income groups,
# "World", "European Union (27)") inside the same file, distinguishable only
# by a non-ISO3 "OWID_"-prefixed code. Country-level analysis must exclude
# these or every ranking/correlation will be distorted by double-counting.
# ---------------------------------------------------------------------------
is_aggregate = raw["iso_code"].astype(str).str.startswith("OWID_")
aggregates = raw[is_aggregate].copy()
countries = raw[~is_aggregate].copy()

quality_log["aggregate_rows_separated"] = len(aggregates)
quality_log["country_rows_retained"] = len(countries)

# Kosovo carries a non-standard OWID code but IS a real country-level entity
# for analysis purposes, so it is restored to the country table.
kosovo_mask = raw["location"] == "Kosovo"
if kosovo_mask.any() and not (~is_aggregate & kosovo_mask).any():
    countries = pd.concat([countries, raw[kosovo_mask]], ignore_index=True)
    aggregates = aggregates[aggregates["location"] != "Kosovo"]
quality_log["country_rows_after_kosovo_fix"] = len(countries)

# ---------------------------------------------------------------------------
# 3. COLUMN-LEVEL QUALITY: drop columns that are 100% empty in this snapshot
# ---------------------------------------------------------------------------
missing_pct = countries.isna().mean() * 100
fully_empty_cols = missing_pct[missing_pct == 100.0].index.tolist()
countries_clean = countries.drop(columns=fully_empty_cols)
quality_log["fully_empty_columns_dropped"] = len(fully_empty_cols)
quality_log["fully_empty_column_names"] = ", ".join(fully_empty_cols)

# ---------------------------------------------------------------------------
# 4. ROW-LEVEL VALIDITY FLAGGING
# Countries with total_cases == 0 AND total_deaths == 0 are not data errors
# to be silently fixed - they reflect genuine non-reporting/under-reporting
# (e.g. North Korea, Turkmenistan) and are flagged, not deleted or imputed.
# ---------------------------------------------------------------------------
countries_clean["data_flag"] = np.where(
    (countries_clean["total_cases"].fillna(0) == 0) & (countries_clean["total_deaths"].fillna(0) == 0),
    "SUSPECTED_NON_REPORTING",
    "OK",
)
quality_log["rows_flagged_suspected_non_reporting"] = int(
    (countries_clean["data_flag"] == "SUSPECTED_NON_REPORTING").sum()
)

# ---------------------------------------------------------------------------
# 5. DERIVED METRICS
# ---------------------------------------------------------------------------
countries_clean["case_fatality_rate_pct"] = (
    countries_clean["total_deaths"] / countries_clean["total_cases"].replace(0, np.nan) * 100
).round(3)

# ---------------------------------------------------------------------------
# 6. DATA QUALITY SCORING (completeness by indicator group)
# ---------------------------------------------------------------------------
groups = {
    "core_case_death": ["total_cases", "new_cases", "total_deaths", "new_deaths",
                         "total_cases_per_million", "total_deaths_per_million"],
    "vaccination": ["total_vaccinations", "people_vaccinated_per_hundred",
                     "people_fully_vaccinated_per_hundred"],
    "socioeconomic": ["gdp_per_capita", "median_age", "hospital_beds_per_thousand",
                       "human_development_index", "population_density"],
}


def completeness(df, cols):
    cols = [c for c in cols if c in df.columns]
    return round(100 * (1 - df[cols].isna().sum().sum() / (len(df) * len(cols))), 2)


for g, cols in groups.items():
    quality_log[f"completeness_{g}_pct"] = completeness(countries_clean, cols)

quality_log["final_curated_country_rows"] = len(countries_clean)
quality_log["final_curated_columns"] = countries_clean.shape[1]

quality_df = pd.DataFrame(list(quality_log.items()), columns=["metric", "value"])

# ---------------------------------------------------------------------------
# 7. STORAGE
# ---------------------------------------------------------------------------
countries_clean.to_csv(f"{DATA}/curated_countries.csv", index=False)
aggregates.to_csv(f"{DATA}/curated_aggregate_regions.csv", index=False)
quality_df.to_csv(f"{DATA}/data_quality_report.csv", index=False)

conn = sqlite3.connect(DB_PATH)
countries_clean.to_sql("curated_countries", conn, if_exists="replace", index=False)
aggregates.to_sql("aggregate_regions", conn, if_exists="replace", index=False)
quality_df.to_sql("data_quality_report", conn, if_exists="replace", index=False)
conn.close()

print("Countries curated:", len(countries_clean))
print("Aggregate rows separated:", len(aggregates))
print("Fully-empty columns dropped:", len(fully_empty_cols), fully_empty_cols)
print()
print(quality_df.to_string(index=False))
