import graphviz

OUT = "/home/claude/covid_project/diagrams"
NAVY = "#0b3d91"
BLUE = "#1c6cd6"
LIGHT = "#eef3fb"

# ---------------------------------------------------------------------------
# 1. ER DIAGRAM
# ---------------------------------------------------------------------------
er = graphviz.Digraph("ER", format="png")
er.attr(rankdir="LR", bgcolor="white", fontname="Helvetica", splines="line")
er.attr("node", shape="none", fontname="Helvetica", fontsize="11")


def entity(name, attrs, pk_attrs=()):
    rows = "".join(
        f'<TR><TD ALIGN="LEFT" BGCOLOR="{"#dbe7fb" if a in pk_attrs else "white"}">{"<B>"+a+"</B>" if a in pk_attrs else a}</TD></TR>'
        for a in attrs
    )
    label = f'''<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" COLOR="{NAVY}">
      <TR><TD BGCOLOR="{NAVY}"><FONT COLOR="white"><B>{name}</B></FONT></TD></TR>
      {rows}
    </TABLE>>'''
    er.node(name, label=label)


entity("Country", ["iso_code (PK)", "location", "continent", "population",
                    "population_density", "median_age", "gdp_per_capita",
                    "hospital_beds_per_thousand", "human_development_index"],
        pk_attrs=["iso_code (PK)"])
entity("CountrySnapshotFact", ["fact_id (PK)", "iso_code (FK)", "last_updated_date",
                                "total_cases", "total_deaths", "total_cases_per_million",
                                "total_deaths_per_million", "case_fatality_rate_pct",
                                "people_vaccinated_per_hundred", "data_flag"],
        pk_attrs=["fact_id (PK)"])
entity("AggregateRegion", ["region_code (PK)", "region_name", "region_type",
                             "total_cases", "total_deaths"],
        pk_attrs=["region_code (PK)"])
entity("DataQualityReport", ["metric_id (PK)", "metric_name", "value"],
        pk_attrs=["metric_id (PK)"])

er.edge("CountrySnapshotFact", "Country", label="describes", color=NAVY, fontsize="9")
er.edge("DataQualityReport", "CountrySnapshotFact", label="measures", color=BLUE, style="dashed", fontsize="9")
er.edge("AggregateRegion", "Country", label="separated from\n(not FK-linked)", color="#999999", style="dotted", fontsize="8")

er.render(f"{OUT}/er_diagram", cleanup=True)

# ---------------------------------------------------------------------------
# 2. USE CASE DIAGRAM
# ---------------------------------------------------------------------------
uc = graphviz.Digraph("UseCase", format="png")
uc.attr(rankdir="LR", bgcolor="white", fontname="Helvetica")
uc.attr("node", fontname="Helvetica", fontsize="11")

with uc.subgraph(name="cluster_system") as c:
    c.attr(label="COVID-19 Real Snapshot Curation & Analysis System", fontname="Helvetica-Bold",
           fontsize="12", color=NAVY, style="rounded", labelloc="t")
    admin_cases = [
        "Acquire Real OWID\nSnapshot Dataset",
        "Separate Countries from\nAggregate Regions",
        "Drop Fully-Empty\nColumns",
        "Flag Non-Reporting\nCountries",
        "Compute Case-Fatality\nRate",
        "Generate Data Quality\nReport",
    ]
    user_cases = [
        "View Ranking &\nCorrelation Dashboard",
        "Run Regression\nAnalysis",
        "Export Curated\nDataset",
    ]
    for u in admin_cases + user_cases:
        c.node(u, shape="ellipse", style="filled", fillcolor=LIGHT, color=NAVY, width="2.4", height="0.7")

uc.node("Admin", shape="plaintext", label="Curation\nAdministrator")
uc.node("Analyst", shape="plaintext", label="Data\nAnalyst / User")

for u in admin_cases:
    uc.edge("Admin", u, color="#888888")
for u in user_cases:
    uc.edge("Analyst", u, color="#888888")

uc.render(f"{OUT}/use_case_diagram", cleanup=True)

# ---------------------------------------------------------------------------
# 3. SYSTEM ARCHITECTURE DIAGRAM
# ---------------------------------------------------------------------------
arch = graphviz.Digraph("Architecture", format="png")
arch.attr(rankdir="LR", bgcolor="white", fontname="Helvetica", nodesep="0.5", ranksep="0.65")
arch.attr("node", shape="box", style="rounded,filled", fontname="Helvetica", fontsize="9.5",
          fillcolor=LIGHT, color=NAVY, width="1.7", height="0.9")

arch.node("SRC", "Real OWID Snapshot\n(GitHub-hosted,\nlive-fetched)")
arch.node("ACQ", "Acquisition\nLayer")
arch.node("SEP", "Entity Separation\n(countries vs.\naggregate regions)")
arch.node("COLQ", "Column Quality\n(drop fully-empty\nindicator columns)")
arch.node("ROWQ", "Row Validity\nFlagging")
arch.node("DERIVE", "Derived Metrics\n(case-fatality rate)")
arch.node("QUAL", "Data Quality &\nGovernance Module")
arch.node("STORE", "Curated Storage\n(CSV + SQLite)")
arch.node("VIZ", "Visualization &\nRegression Layer")
arch.node("USER", "Data Analyst /\nEnd User", shape="ellipse", fillcolor="white")

arch.edge("SRC", "ACQ")
arch.edge("ACQ", "SEP")
arch.edge("SEP", "COLQ")
arch.edge("COLQ", "ROWQ")
arch.edge("ROWQ", "DERIVE")
arch.edge("DERIVE", "QUAL")
arch.edge("QUAL", "STORE")
arch.edge("STORE", "VIZ")
arch.edge("VIZ", "USER")

arch.render(f"{OUT}/architecture_diagram", cleanup=True)

# ---------------------------------------------------------------------------
# 4. METHODOLOGY FLOWCHART
# ---------------------------------------------------------------------------
flow = graphviz.Digraph("Flow", format="png")
flow.attr(bgcolor="white", fontname="Helvetica")
flow.attr("node", shape="box", style="rounded,filled", fillcolor=LIGHT, color=NAVY,
          fontname="Helvetica", fontsize="10", width="2.8")

steps = [
    "Start",
    "Acquire real OWID COVID-19\nlatest-snapshot dataset (live fetch)",
    "Separate true countries from\nOWID aggregate/region rows",
    "Identify and drop columns that\nare 100% empty in this snapshot",
    "Flag countries with implausible\nall-zero case/death values",
    "Compute derived metric:\ncase-fatality rate",
    "Generate data quality &\ngovernance report",
    "Store curated dataset\n(CSV + SQLite)",
    "Visualize rankings & correlations;\nfit regression model",
    "End",
]
for i, s in enumerate(steps):
    shape = "oval" if s in ("Start", "End") else "box"
    flow.node(f"s{i}", s, shape=shape)
for i in range(len(steps) - 1):
    flow.edge(f"s{i}", f"s{i+1}")

flow.render(f"{OUT}/methodology_flowchart", cleanup=True)

print("Diagrams generated in", OUT)
