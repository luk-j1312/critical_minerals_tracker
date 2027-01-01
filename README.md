# Critical minerals concentration tracker
Trade concentration by mineral from UN Comtrade, with USGS production figures. Exports to World need no key; country-to-country data needs a free Comtrade key.

## Dashboard
Map, trade routes, China dependence, disruption and HHI heatmap, 2017-2025.

    pip install -r requirements.txt
    python pull.py
    python pull_trade.py    # needs COMTRADE_KEY, adds routes, China dependence and disruption
    python -m streamlit run dashboard.py

`pull.py` is resumable (cached responses are skipped) and writes `output/coverage.csv`. After that only the last command is needed.

For the production view, download `MCS2026_Commodities_Data.csv` from doi.org/10.5066/P1WKQ63T into `data/usgs/`.

## Command line version
    python -m unittest
    python run.py --demo
    python run.py --minerals natural_graphite --years 2022 2023
    python run.py
Outputs go in `output/`. Responses are cached in `data/cache/`, so rerunning is free. Delete a file there to refetch.

## Read before citing numbers
- The risk score is (1-w) x HHI/100 + w x China's share in %, with w set by the slider. It is a screening aid, not a forecast.
- Weight mode: some importers don't report weights and some weights look like unit errors. Heed the warnings, and rerun `pull_trade.py` once after updating to fetch weights.
- The dashboard builds export shares from importers' reports by default (switch in the sidebar). `run.py` uses exporters' own reports, so its numbers differ.
- These are EXPORT shares, not mine or refining production. Transit hubs and re-exports show up; domestic use doesn't.
- Value based, so price swings move the shares.
- "basket" codes contain other materials.
- Recent years are missing reporters (flagged on the charts). Missing exporters also never show as zero, they just vanish, so a major producer that doesn't report is left out of export shares.
- HS codes and policy event dates haven't been checked against official sources. Check them against the WCO HS 2022 list, including 2017->2022 changes.
- Gallium/germanium is HS 811292, a mixed basket whose contents changed in HS 2022. It is not a gallium or germanium figure.
