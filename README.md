# Critical minerals concentration tracker
Who controls trade in critical minerals? An interactive dashboard built on UN Comtrade trade data and USGS production figures, 2017-2025.

## What's in it
- Overview of the top exporter, China's share and concentration (HHI) over time, with policy events marked
- World map and trade routes
- China dependence by importer, and a simple export disruption simulator
- Mine/refinery production vs export concentration
- Risk ranking across minerals and a concentration heatmap
- Switches for value or net weight, and for importers' or exporters' reports (under Advanced in the sidebar)

## Setup
    pip install -r requirements.txt
    python pull.py

Country-to-country data needs a free key from the [UN Comtrade developer portal](https://comtradedeveloper.un.org). In PowerShell:

    $env:COMTRADE_KEY="your key"
    python pull_trade.py

Never put the key in a file in this folder. Both pulls cache responses in `data/cache/`, so rerunning is free. Delete a file there to refetch.

## Launch
    python -m streamlit run dashboard.py

Without `pull_trade.py` the routes, China dependence, disruption and weight views are unavailable, and export shares come from exporters' reports.

The USGS Mineral Commodity Summaries 2026 file is included in `data/usgs/` (doi.org/10.5066/P1WKQ63T).

## Tests and command line
    python -m unittest
    python run.py --demo
    python run.py --minerals natural_graphite --years 2022 2023

`run.py` uses exporters' own reports, so its numbers differ from the dashboard's default. Outputs go in `output/`.

## Read before citing numbers
- These are trade shares, not mine or refining production. Transit hubs and re-exports show up; domestic use doesn't.
- By default export shares are built from importers' reports. Sales to countries that didn't report are missing, and values include shipping and insurance.
- With exporters' reports, a major producer that doesn't report is left out completely.
- Value shares move with prices. Weight is the whole traded product, not contained metal, has gaps, and some entries look like unit errors. Heed the warnings.
- Recent years are missing reporters (flagged on the charts).
- The risk score is (1-w) x HHI/100 + w x China's export share in %, with w set by a slider. It is a screening aid, not a forecast or an established index.
- "basket" codes contain other materials. Gallium/germanium is HS 811292, a mixed basket whose contents changed in HS 2022, so it is not a gallium or germanium figure.
- HS codes and policy event dates haven't been checked against official sources.
