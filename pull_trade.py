#country-to-country imports and exports, needs COMTRADE_KEY. one call per code-year = 135 calls, free limit is 500 a day
import json,os,time,urllib.parse,urllib.error
import pandas as pd
from minerals import MINERALS
from fetch import get_json,CACHE
from pull import OUT,YEARS
URL="https://comtradeapi.un.org/data/v1/get/C/A/HS"
CAP=100000

def fetch_trade(code,year,key):
    path=CACHE/f"biw_{code}_{year}.json"
    if path.exists(): return json.loads(path.read_text())
    q=urllib.parse.urlencode({"period":year,"cmdCode":code,"flowCode":"M,X","partner2Code":0,
        "customsCode":"C00","motCode":0,"maxRecords":CAP})
    res=get_json(f"{URL}?{q}",headers={"Ocp-Apim-Subscription-Key":key})
    if res.get("error"): raise RuntimeError(res["error"])
    rows=[[r["flowCode"],int(r["reporterCode"]),int(r["partnerCode"]),float(r.get("primaryValue") or 0),float(r.get("netWgt") or 0)] for r in res.get("data") or []]
    if rows: path.write_text(json.dumps(rows))
    time.sleep(1.5)
    return rows

def main():
    key=os.environ.get("COMTRADE_KEY","").strip()
    if not key: raise SystemExit("set COMTRADE_KEY first, see README")
    OUT.mkdir(exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    frames,cover,stop=[],[],False
    for m,info in MINERALS.items():
        for y in YEARS:
            print(m,y,flush=True)
            rows,ok=[],True
            for c in info["codes"]:
                got,state=[],"failed"
                if not stop or (CACHE/f"biw_{c}_{y}.json").exists():
                    try:
                        got=fetch_trade(c,y,key)
                        state="truncated" if len(got)>=CAP else "complete"
                    except urllib.error.HTTPError as e:
                        print(f"  HTTP {e.code}")
                        stop=e.code in (401,403) #bad key or quota used up, don't keep hitting it
                    except Exception as e: print(f"  failed: {e}")
                for f in "MX":
                    n=sum(r[0]==f for r in got)
                    s="empty" if state=="complete" and not n else state
                    cover.append({"mineral":m,"code":c,"year":y,"flow":f,"status":s,"rows":n})
                    ok&=s=="complete"
                rows+=got
            if ok:
                df=pd.DataFrame(rows,columns=["flow","reporter","partner","value","weight"])
                #covered = the part of the value that came with a weight, so gaps stay visible after summing codes
                df["covered"]=df["value"].where(df["weight"]>0,0)
                df=df.groupby(["flow","reporter","partner"],as_index=False)[["value","weight","covered"]].sum()
                frames.append(df.assign(mineral=m,year=y))
    cover=pd.DataFrame(cover)
    cover.to_csv(OUT/"coverage_trade.csv",index=False)
    print(cover["status"].value_counts().to_string())
    if frames: pd.concat(frames,ignore_index=True).to_csv(OUT/"trade.csv",index=False)

if __name__=="__main__": main()
