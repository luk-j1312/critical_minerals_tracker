#USGS Mineral Commodity Summaries 2026 world production and reserves
from pathlib import Path
import pandas as pd
PATH=Path(__file__).parent/"data"/"usgs"/"MCS2026_Commodities_Data.csv"
#our group -> (USGS chapter, production stage). no entry = USGS has nothing comparable
MAP={"natural_graphite":("GRAPHITE (NATURAL)","Mine"),"lithium_chemicals":("LITHIUM","Mine"),
    "cobalt_ores":("COBALT","Mine"),"cobalt_intermediates":("COBALT","Mine"),
    "nickel_ores":("NICKEL","Mine"),"nickel_unwrought":("NICKEL","Mine"),
    "rare_earth_metals":("RARE EARTHS","Mine"),"rare_earth_compounds":("RARE EARTHS","Mine"),
    "antimony_unwrought":("ANTIMONY","Mine"),"tungsten_ores":("TUNGSTEN","Mine"),
    "copper_ores":("COPPER","Mine"),"copper_cathodes":("COPPER","Refinery")}
NAMES={"Burma":"Myanmar","Congo (Kinshasa)":"DR Congo","Korea, Republic of":"South Korea","Korea, North":"North Korea",
    "United States":"USA","Turkey":"Türkiye"}

def load(): return pd.read_csv(PATH,encoding="cp1252",dtype=str)

def number(s): return pd.to_numeric(s.str.replace(",","").str.lstrip(">").str.replace("—","0"),errors="coerce")

def producers(d,mineral,year=2024,reserves=False):
    #country shares of the USGS world total. withheld values stay out of the named rows but are inside the total
    if mineral not in MAP: return pd.DataFrame(),[]
    chapter,stage=MAP[mineral]
    kind="Reserves" if reserves else f"{stage} production"
    x=d[(d["MCS chapter"]==chapter)&d["Section"].str.startswith("World",na=False)&(d["Year"]==str(2025 if reserves else year))
        &d["Statistics_detail"].str.startswith(kind,na=False)]
    total=number(x[x["Country"]=="World total"]["Value"]).dropna()
    x=x[(x["Country"]!="World total")&~x["Statistics_detail"].str.endswith("rounded")]
    if x.empty or total.empty: return pd.DataFrame(),[]
    x=x.assign(value=number(x["Value"]),country=x["Country"].replace(NAMES))
    missing=sorted(x[x["value"].isna()]["country"])
    x=x.dropna(subset=["value"])
    x=x.assign(share=x["value"]/total.iloc[0]).sort_values("share",ascending=False)
    return x[["country","value","share"]],missing

def hhi(d):
    #"Other countries" is many producers lumped together, so leave it out. makes this a slight lower bound
    s=d[d["country"]!="Other countries"]["share"]
    return ((s*100)**2).sum()
