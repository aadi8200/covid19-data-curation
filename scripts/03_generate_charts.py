import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

DATA = "/home/claude/covid_project/data"
FIG = "/home/claude/covid_project/figures"

df = pd.read_csv(f"{DATA}/curated_countries.csv")
quality = pd.read_csv(f"{DATA}/data_quality_report.csv")

NAVY = "#0b3d91"
BLUE = "#1c6cd6"
plt.rcParams.update({"font.size": 10, "figure.facecolor": "white"})

# ---------------------------------------------------------------------------
# Fig A: Top 15 countries by total_cases_per_million
# ---------------------------------------------------------------------------
top_cases = df.dropna(subset=["total_cases_per_million"]).nlargest(15, "total_cases_per_million")
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.barh(top_cases["location"][::-1], top_cases["total_cases_per_million"][::-1], color=BLUE)
ax.set_xlabel("Total confirmed cases per million population")
ax.set_title("Top 15 Countries by Cumulative COVID-19 Cases per Million (Curated Real Data)")
fig.tight_layout()
fig.savefig(f"{FIG}/fig_a_top_cases_per_million.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig B: Top 15 countries by total_deaths_per_million
# ---------------------------------------------------------------------------
top_deaths = df.dropna(subset=["total_deaths_per_million"]).nlargest(15, "total_deaths_per_million")
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.barh(top_deaths["location"][::-1], top_deaths["total_deaths_per_million"][::-1], color=NAVY)
ax.set_xlabel("Total deaths per million population")
ax.set_title("Top 15 Countries by Cumulative COVID-19 Deaths per Million (Curated Real Data)")
fig.tight_layout()
fig.savefig(f"{FIG}/fig_b_top_deaths_per_million.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig C: Vaccination completeness reality check - only 6 countries had
# non-null vaccination coverage in this real "latest" snapshot
# ---------------------------------------------------------------------------
vax = df.dropna(subset=["people_vaccinated_per_hundred"]).sort_values("people_vaccinated_per_hundred", ascending=False)
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(vax["location"], vax["people_vaccinated_per_hundred"], color="#2ca58d")
for i, v in enumerate(vax["people_vaccinated_per_hundred"]):
    ax.text(i, v + 1, f"{v:.1f}%", ha="center", fontsize=9)
ax.set_ylabel("People vaccinated (%)")
ax.set_title(f"Vaccination Coverage — Only {len(vax)} of 235 Countries Had\nNon-Null Data in This Real Snapshot")
ax.set_ylim(0, 100)
fig.tight_layout()
fig.savefig(f"{FIG}/fig_c_vaccination_reality_check.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig D: Data quality summary
# ---------------------------------------------------------------------------
q = quality.set_index("metric")["value"]
labels = [
    "Aggregate region rows separated from countries",
    "Fully-empty columns dropped",
    "Rows flagged: suspected non-reporting",
    "Core case/death completeness (%)",
    "Vaccination-field completeness (%)",
    "Socioeconomic-field completeness (%)",
]
values = [
    float(q["aggregate_rows_separated"]),
    float(q["fully_empty_columns_dropped"]),
    float(q["rows_flagged_suspected_non_reporting"]),
    float(q["completeness_core_case_death_pct"]),
    float(q["completeness_vaccination_pct"]),
    float(q["completeness_socioeconomic_pct"]),
]
colors = ["#f26a4b", "#f26a4b", "#f26a4b", "#2ca58d", "#2ca58d", "#2ca58d"]
fig, ax = plt.subplots(figsize=(9, 4.5))
bars = ax.barh(labels, values, color=colors)
for b, v in zip(bars, values):
    ax.text(v + 1, b.get_y() + b.get_height() / 2, f"{v:g}", va="center", fontsize=9)
ax.set_title("Data Quality & Curation Summary (Real Collected Snapshot)")
fig.tight_layout()
fig.savefig(f"{FIG}/fig_d_quality_summary.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig E: GDP per capita vs Deaths per million (scatter + trend line)
# ---------------------------------------------------------------------------
sub = df.dropna(subset=["gdp_per_capita", "total_deaths_per_million"])
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.scatter(sub["gdp_per_capita"], sub["total_deaths_per_million"], alpha=0.6, color=BLUE, edgecolor="white")
z = np.polyfit(sub["gdp_per_capita"], sub["total_deaths_per_million"], 1)
xs = np.linspace(sub["gdp_per_capita"].min(), sub["gdp_per_capita"].max(), 100)
ax.plot(xs, np.polyval(z, xs), "--", color="#f26a4b", linewidth=2, label="Linear trend")
ax.set_xlabel("GDP per capita (current US$)")
ax.set_ylabel("Total deaths per million")
ax.set_title("GDP per Capita vs. COVID-19 Deaths per Million (n={})".format(len(sub)))
ax.legend()
fig.tight_layout()
fig.savefig(f"{FIG}/fig_e_gdp_vs_deaths.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig F: Correlation heatmap of key numeric indicators
# ---------------------------------------------------------------------------
corr_cols = ["total_cases_per_million", "total_deaths_per_million", "case_fatality_rate_pct",
             "gdp_per_capita", "median_age", "hospital_beds_per_thousand",
             "human_development_index", "population_density"]
corr = df[corr_cols].corr()
fig, ax = plt.subplots(figsize=(7.5, 6.5))
im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr_cols)))
ax.set_xticklabels(corr_cols, rotation=45, ha="right", fontsize=8)
ax.set_yticks(range(len(corr_cols)))
ax.set_yticklabels(corr_cols, fontsize=8)
for i in range(len(corr_cols)):
    for j in range(len(corr_cols)):
        ax.text(j, i, f"{corr.values[i,j]:.2f}", ha="center", va="center", fontsize=7,
                 color="white" if abs(corr.values[i, j]) > 0.5 else "black")
fig.colorbar(im, ax=ax, shrink=0.8)
ax.set_title("Correlation Matrix: Pandemic Outcomes vs. Socioeconomic Indicators")
fig.tight_layout()
fig.savefig(f"{FIG}/fig_f_correlation_heatmap.png", dpi=160)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig G: Basic ML — Linear Regression predicting deaths/million from
# socioeconomic indicators (appropriate for this cross-sectional dataset)
# ---------------------------------------------------------------------------
feat_cols = ["gdp_per_capita", "median_age", "hospital_beds_per_thousand", "human_development_index"]
ml_df = df.dropna(subset=feat_cols + ["total_deaths_per_million"])
X = ml_df[feat_cols].values
y = ml_df["total_deaths_per_million"].values
model = LinearRegression().fit(X, y)
y_pred = model.predict(X)
r2 = r2_score(y, y_pred)

fig, ax = plt.subplots(figsize=(7, 6))
ax.scatter(y, y_pred, alpha=0.6, color=NAVY, edgecolor="white")
lims = [min(y.min(), y_pred.min()), max(y.max(), y_pred.max())]
ax.plot(lims, lims, "--", color="#f26a4b", linewidth=1.5, label="Perfect prediction")
ax.set_xlabel("Actual deaths per million")
ax.set_ylabel("Predicted deaths per million")
ax.set_title(f"Basic ML: Linear Regression Fit (n={len(ml_df)}, R\u00b2={r2:.3f})")
ax.legend()
fig.tight_layout()
fig.savefig(f"{FIG}/fig_g_ml_regression.png", dpi=160)
plt.close(fig)

print("R-squared:", round(r2, 4))
print("Coefficients:")
for c, coef in zip(feat_cols, model.coef_):
    print(f"  {c}: {coef:.4f}")
print("Intercept:", model.intercept_)
print("Regression sample size:", len(ml_df))
print("All charts generated in", FIG)
