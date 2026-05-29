# The Green Arithmetic of EVs

A state-by-state analysis of when an electric vehicle actually beats a hybrid on carbon, and where the Inflation Reduction Act's $7,500 credit buys the most emissions reduction.

An EV has no tailpipe, so all of its operating emissions happen at the power plant that charges it. An EV is therefore only as clean as the local grid. This project quantifies the consequence across all 50 states plus DC.

## Findings

1. **The dirty EV paradox.** In 8 states (West Virginia, Wyoming, Kentucky, Indiana, Utah, Missouri, Hawaii, and North Dakota) a new battery-electric car emits *more* operating CO2 per mile than a 52 MPG Toyota Prius hybrid, because those grids are coal-heavy. The breakeven is a grid intensity of about 1,196 lb CO2/MWh.
2. **The IRA's unequal carbon ROI.** The IRA's flat $7,500 clean-vehicle credit (in effect 2023 through September 30, 2025, when it was repealed) bought wildly different amounts of carbon reduction by state, from about $149 per ton avoided in Vermont to $808 per ton in West Virginia, a 5x spread. The EPA social cost of carbon (~$190/ton) is the benchmark for whether a dollar of abatement is worth it. The analysis doubles as a blueprint for what a smarter, grid-weighted replacement credit could look like.
3. **Adoption barely tracks the grid.** EV registrations per 1,000 residents correlate with grid cleanliness at only r = -0.33. Adoption is driven far more by income, incentives, and charging infrastructure than by how clean the local electricity is.

## Methodology

Operating emissions only, kept consistent on both sides:

- **EV:** each state's 2022 grid CO2 output rate (EPA eGRID) at 0.315 kWh/mi at generation (0.30 kWh/mi real-world consumption grossed up ~5% for transmission and distribution losses).
- **Gas:** EPA tailpipe factor of 19.59 lb CO2/gallon. Prius at 52 MPG combined; average new car at 26 MPG (EPA MY2022 real-world average).
- **IRA efficiency:** $7,500 divided by lifetime CO2 avoided over 150,000 miles vs. the average new car.

**Boundary note.** This is operating carbon only. It excludes vehicle and battery manufacturing (which favors the gas cars) and the upstream emissions of refining and transporting gasoline (which favors the EV). Including both would shift individual numbers, but the state ranking, the eight-state result, and the 5x policy spread are driven by grid intensity and are robust to the boundary choice.

## Data sources (all public, no API key)

| Dataset | Source |
|---|---|
| Grid carbon intensity (lb CO2/MWh, 2022) | EPA eGRID2022 Summary Tables, Table 3 |
| EV registrations by state (2023) | US DOE Alternative Fuels Data Center |
| State population (2023) | US Census Bureau, NST-EST2023 |

## Repo contents

```
notebook.ipynb   Annotated analysis, runs top to bottom
analyze.py       Same logic as a standalone script
data/            Raw source files (EPA, DOE, Census)
charts/          Exported interactive Plotly maps + results.csv
requirements.txt Dependencies
```

## Running it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python analyze.py        # writes charts/ and results.csv
# or open notebook.ipynb in Jupyter
```

## Results

`charts/results.csv` contains the full per-state table: grid intensity, per-mile CO2 for the EV / Prius / average car, the EV-vs-Prius gap, the benefit classification, IRA dollars per ton avoided, and EV adoption per 1,000 residents.

Built with Python, pandas, NumPy, and Plotly by [Carter Jaquette](https://carterjacket.github.io).
