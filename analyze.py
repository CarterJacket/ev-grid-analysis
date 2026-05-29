"""
The green arithmetic of EVs: a state-by-state reality check.

Compares the operating CO2 emissions of an average battery-electric vehicle
(charged on each state's grid) against a Toyota Prius hybrid and an average new
gasoline car, then evaluates how efficiently the IRA's $7,500 clean-vehicle
credit buys carbon reductions in each state.

Emissions boundary (kept consistent and honest):
  - EV  -> grid GENERATION emissions only (EPA eGRID state output rate)
  - Gas -> tailpipe COMBUSTION emissions only (EPA 8,887 g CO2 / gallon)
  Neither figure includes vehicle or battery manufacturing, nor the upstream
  emissions of producing gasoline. Adding battery manufacturing would push the
  EV breakeven further toward "worse"; adding gasoline's upstream (~+25%) would
  push it back. We flag both caveats rather than pick the flattering boundary.

Data sources (all public, no API key):
  - EPA eGRID2022 Summary Tables, Table 3 (State Output Emission Rates), lb CO2/MWh
  - DOE AFDC, Electric Vehicle Registrations by State (Dec 31, 2023)
  - US Census Bureau, State Population Estimates (NST-EST2023)
"""

import json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# ----------------------------------------------------------------------------
# Assumptions (all documented on the portfolio page)
# ----------------------------------------------------------------------------
GAS_CO2_LB_PER_GAL = 19.59      # EPA: 8,887 g CO2/gal tailpipe = 19.59 lb
PRIUS_MPG          = 52.0       # Toyota Prius combined real-world
AVG_CAR_MPG        = 26.0       # EPA Automotive Trends, MY2022 real-world avg
EV_WALL_KWH_PER_MI = 0.30       # Real-world consumption at the wall (incl. charging loss)
TD_LOSS_GROSSUP    = 1.05       # Gross up ~5% for transmission & distribution losses
EV_GEN_KWH_PER_MI  = EV_WALL_KWH_PER_MI * TD_LOSS_GROSSUP  # at generation = 0.315
LIFETIME_MILES     = 150_000    # EPA/DOE standard vehicle lifetime
IRA_CREDIT         = 7_500      # 30D clean vehicle credit (max)
LB_PER_METRIC_TON  = 2204.62
SOCIAL_COST_CARBON = 190        # EPA 2023 social cost of carbon ($/ton CO2)

STATE_ABBREV = {
    'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA',
    'Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC',
    'Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL',
    'Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA',
    'Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN',
    'Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV',
    'New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY',
    'North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR',
    'Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD',
    'Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA',
    'Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY',
}
STATE_NAME = {v: k for k, v in STATE_ABBREV.items()}


def load_grid():
    """EPA eGRID Table 3: state CO2 output rate (lb/MWh)."""
    t3 = pd.read_excel("data/egrid2022_summary_tables.xlsx", sheet_name="Table 3", header=None)
    df = t3.iloc[4:, [1, 2]].copy()
    df.columns = ["state", "grid_co2_lb_mwh"]
    df = df.dropna()
    df["grid_co2_lb_mwh"] = pd.to_numeric(df["grid_co2_lb_mwh"], errors="coerce")
    df = df[df["state"].isin(STATE_NAME.keys())].reset_index(drop=True)
    return df


def load_ev():
    """DOE AFDC EV registrations by state (2023)."""
    ev = pd.read_excel("data/ev_registrations_2023.xlsx",
                       sheet_name="EV Registration Counts in 2023", header=None)
    df = ev.iloc[3:, [1, 2]].copy()
    df.columns = ["state_name", "ev_count"]
    df = df[df["state_name"] != "Total"].dropna()
    df["ev_count"] = pd.to_numeric(df["ev_count"], errors="coerce")
    df["state"] = df["state_name"].map(STATE_ABBREV)
    return df[["state", "ev_count"]].dropna()


def load_pop():
    """Census state population estimate (2023)."""
    pop = pd.read_csv("data/nst_est2023_pop.csv")
    pop = pop[pop["SUMLEV"] == 40]  # state-level rows only
    pop["state"] = pop["NAME"].map(STATE_ABBREV)
    return pop[["state", "POPESTIMATE2023"]].rename(
        columns={"POPESTIMATE2023": "population"}).dropna()


def build():
    df = load_grid().merge(load_ev(), on="state", how="left") \
                    .merge(load_pop(), on="state", how="left")
    df["state_name"] = df["state"].map(STATE_NAME)

    # Operating CO2 per mile (lb/mi)
    df["ev_co2_lb_mi"]    = df["grid_co2_lb_mwh"] * EV_GEN_KWH_PER_MI / 1000.0
    prius_co2_lb_mi       = GAS_CO2_LB_PER_GAL / PRIUS_MPG
    avgcar_co2_lb_mi      = GAS_CO2_LB_PER_GAL / AVG_CAR_MPG
    df["prius_co2_lb_mi"] = prius_co2_lb_mi
    df["avgcar_co2_lb_mi"]= avgcar_co2_lb_mi

    # EV vs Prius gap (positive = EV dirtier than the hybrid)
    df["ev_minus_prius_lb_mi"] = df["ev_co2_lb_mi"] - prius_co2_lb_mi
    df["ev_worse_than_prius"]  = df["ev_minus_prius_lb_mi"] > 0

    # EV advantage vs average new gas car (% lower)
    df["ev_pct_better_than_avgcar"] = (avgcar_co2_lb_mi - df["ev_co2_lb_mi"]) / avgcar_co2_lb_mi * 100

    # Classification for the map
    def classify(r):
        if r["ev_co2_lb_mi"] > prius_co2_lb_mi:
            return "EV worse than a Prius"
        if r["ev_co2_lb_mi"] > 0.5 * avgcar_co2_lb_mi:
            return "Modest benefit"
        return "Clear benefit"
    df["category"] = df.apply(classify, axis=1)

    # IRA efficiency: $/ton CO2 avoided vs average new gas car over the car's life
    df["tons_avoided"] = (avgcar_co2_lb_mi - df["ev_co2_lb_mi"]) * LIFETIME_MILES / LB_PER_METRIC_TON
    df["ira_dollars_per_ton"] = IRA_CREDIT / df["tons_avoided"]

    # Adoption intensity
    df["ev_per_1k"] = df["ev_count"] / df["population"] * 1000.0
    return df


def make_charts(df):
    accent, teal, red, ink = "#C4652A", "#1D9E75", "#C0392B", "#1A1A18"
    font = dict(family="DM Sans, sans-serif", color=ink)

    # --- Map 1: the dirty EV paradox ---
    cat_order = ["EV worse than a Prius", "Modest benefit", "Clear benefit"]
    cmap = {"EV worse than a Prius": red, "Modest benefit": "#E8B04B", "Clear benefit": teal}
    m1 = px.choropleth(df, locations="state", locationmode="USA-states",
                       color="category", scope="usa",
                       category_orders={"category": cat_order},
                       color_discrete_map=cmap,
                       hover_name="state_name",
                       labels={
                           "grid_co2_lb_mwh": "Grid intensity (lb CO2/MWh)",
                           "ev_co2_lb_mi": "EV operating CO2 (lb/mi)",
                       },
                       hover_data={"grid_co2_lb_mwh": ":.0f", "ev_co2_lb_mi": ":.3f",
                                   "state": False, "category": False})
    m1.update_layout(font=font, margin=dict(l=0, r=0, t=10, b=0), height=460,
                     legend=dict(orientation="h", yanchor="bottom", y=-0.05, xanchor="center", x=0.5),
                     legend_title_text="", geo=dict(bgcolor="rgba(0,0,0,0)", lakecolor="#FAF9F6"),
                     paper_bgcolor="rgba(0,0,0,0)")

    # --- Map 2: IRA $/ton CO2 avoided ---
    m2 = px.choropleth(df, locations="state", locationmode="USA-states",
                       color="ira_dollars_per_ton", scope="usa",
                       color_continuous_scale=["#1D9E75", "#E8B04B", "#C0392B"],
                       hover_name="state_name",
                       labels={"ira_dollars_per_ton": "IRA cost ($/ton CO2 avoided)"},
                       hover_data={"ira_dollars_per_ton": ":$.0f", "state": False})
    m2.update_layout(font=font, margin=dict(l=0, r=0, t=10, b=0), height=460,
                     coloraxis_colorbar=dict(title="$/ton"),
                     geo=dict(bgcolor="rgba(0,0,0,0)", lakecolor="#FAF9F6"),
                     paper_bgcolor="rgba(0,0,0,0)")

    # --- Chart 3: adoption vs grid cleanliness ---
    s = df.dropna(subset=["ev_per_1k"]).copy()
    s["ev_vs_prius"] = s["ev_worse_than_prius"].map(
        {True: "Dirtier than Prius", False: "Cleaner than Prius"})
    sc = px.scatter(s, x="grid_co2_lb_mwh", y="ev_per_1k", text="state",
                    color="ev_vs_prius",
                    color_discrete_map={"Dirtier than Prius": red, "Cleaner than Prius": teal},
                    labels={"grid_co2_lb_mwh": "Grid carbon intensity (lb CO2/MWh)",
                            "ev_per_1k": "EVs per 1,000 residents",
                            "ev_vs_prius": "EV vs. Prius"},
                    hover_data={"ev_vs_prius": False})
    sc.update_traces(textposition="top center", textfont_size=9,
                     marker=dict(size=10, line=dict(width=0.5, color="white")))
    sc.update_layout(font=font, showlegend=False, margin=dict(l=10, r=10, t=10, b=10), height=480,
                     paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                     xaxis=dict(gridcolor="rgba(0,0,0,0.06)"),
                     yaxis=dict(gridcolor="rgba(0,0,0,0.06)"))

    cfg = dict(full_html=True, include_plotlyjs="cdn",
               config={"displayModeBar": False, "responsive": True})
    style = "<style>html,body{margin:0;padding:0;background:transparent;font-family:'DM Sans',sans-serif;}</style>"
    for name, fig in [("map_dirty_ev", m1), ("map_ira_efficiency", m2), ("scatter_adoption", sc)]:
        html = fig.to_html(**cfg).replace("</head>", style + "</head>")
        with open(f"charts/{name}.html", "w") as f:
            f.write(html)
    print("charts written: map_dirty_ev, map_ira_efficiency, scatter_adoption")


def summarize(df):
    prius = df["prius_co2_lb_mi"].iloc[0]
    avgcar = df["avgcar_co2_lb_mi"].iloc[0]
    worse = df[df["ev_worse_than_prius"]].sort_values("grid_co2_lb_mwh", ascending=False)
    stats = {
        "n_states": int(df.shape[0]),
        "n_ev_worse_than_prius": int(df["ev_worse_than_prius"].sum()),
        "worse_states": worse["state_name"].tolist(),
        "prius_co2_lb_mi": round(float(prius), 4),
        "avgcar_co2_lb_mi": round(float(avgcar), 4),
        "cleanest": df.nsmallest(3, "grid_co2_lb_mwh")[["state_name", "grid_co2_lb_mwh", "ev_co2_lb_mi"]].to_dict("records"),
        "dirtiest": df.nlargest(3, "grid_co2_lb_mwh")[["state_name", "grid_co2_lb_mwh", "ev_co2_lb_mi"]].to_dict("records"),
        "ira_best": df.nsmallest(3, "ira_dollars_per_ton")[["state_name", "ira_dollars_per_ton"]].to_dict("records"),
        "ira_worst": df.nlargest(3, "ira_dollars_per_ton")[["state_name", "ira_dollars_per_ton"]].to_dict("records"),
        "ira_min": round(float(df["ira_dollars_per_ton"].min())),
        "ira_max": round(float(df["ira_dollars_per_ton"].max())),
        "natl_avg_pct_better": round(float(df["ev_pct_better_than_avgcar"].mean()), 1),
        "social_cost_carbon": SOCIAL_COST_CARBON,
    }
    with open("charts/stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    df.sort_values("grid_co2_lb_mwh", ascending=False).to_csv("charts/results.csv", index=False)
    print(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    data = build()
    make_charts(data)
    summarize(data)
