#pulls every mineral-year (keyless, exports to World only) and writes the files the dashboard reads
from pathlib import Path
import pandas as pd
from minerals import MINERALS
from fetch import fetch_exports,reporter_names,CAP
from analyze import to_frame,shares,summarize
OUT=Path(__file__).parent/"output"
YEARS=range(2017,2026)

def status(code,year):
    try: rows=fetch_exports(code,year)
    except Exception as e:
        print(f"  failed: {e}")
        return "failed",[]
    if not rows: return "empty",[]
    return ("truncated" if len(rows)>=CAP else "complete"),rows

def main():
    OUT.mkdir(exist_ok=True)
    frames,cover=[],[]
    for m,info in MINERALS.items():
        for y in YEARS:
            print(m,y,flush=True)
            got=[(c,*status(c,y)) for c in info["codes"]]
            cover+=[{"mineral":m,"code":c,"year":y,"flow":"X","status":s,"rows":len(r)} for c,s,r in got]
            #every code has to be complete, a partial group would give a fake HHI
            if all(s=="complete" for _,s,_ in got):
                frames.append(to_frame([r for _,_,rs in got for r in rs],m,y))
    cover=pd.DataFrame(cover)
    cover.to_csv(OUT/"coverage.csv",index=False)
    print(cover["status"].value_counts().to_string())
    if not frames: raise SystemExit("no data pulled, check the messages above")
    raw=pd.concat(frames,ignore_index=True)
    res=summarize(raw)
    res.to_csv(OUT/"summary.csv",index=False)
    ref=pd.DataFrame(list(reporter_names().items()),columns=["reporter","country"])
    import json
    from fetch import CACHE
    iso={int(r["id"]):r.get("reporterCodeIsoAlpha3") for r in json.loads((CACHE/"reporters.json").read_text())["results"] if str(r["id"]).isdigit()}
    ref["iso3"]=ref["reporter"].map(iso)
    s=shares(raw).merge(ref,on="reporter",how="left").merge(res[["mineral","year","incomplete"]],on=["mineral","year"])
    s.to_csv(OUT/"shares.csv",index=False)

if __name__=="__main__": main()
