import json,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
BASE="https://comtradeapi.un.org/public/v1/preview/C/A/HS"
NAMES_URL="https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
CACHE=Path(__file__).parent/"data"/"cache"
CAP=500

def save(path,text):
    #write then rename, so an interrupted run can't leave a half-written cache file
    tmp=path.with_suffix(".tmp")
    tmp.write_text(text)
    tmp.replace(path)

def get_json(url,tries=5,headers={}):
    for i in range(tries):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"minerals-tracker",**headers})
            with urllib.request.urlopen(req,timeout=60) as r:
                return json.loads(r.read().decode("utf-8-sig"))
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504): raise
            wait=10*(i+1)
        except (urllib.error.URLError,TimeoutError):
            wait=5*(i+1)
        print(f"  retry in {wait}s")
        time.sleep(wait)
    raise RuntimeError(f"gave up on {url}")

def fetch_exports(code,year,pause=2.0):
    path=CACHE/f"{code}_{year}.json"
    if path.exists(): return json.loads(path.read_text())
    q=urllib.parse.urlencode({"period":year,"cmdCode":code,"flowCode":"X","partnerCode":0,
        "partner2Code":0,"customsCode":"C00","motCode":0})
    res=get_json(f"{BASE}?{q}")
    if res.get("error"): raise RuntimeError(f"{code} {year}: {res['error']}")
    rows=res.get("data") or []
    if len(rows)>=CAP: print(f"  WARNING {code} {year} hit the {CAP} row cap, data is cut off")
    CACHE.mkdir(parents=True,exist_ok=True)
    if rows: save(path,json.dumps(rows)) #don't cache empties, data may show up later
    time.sleep(pause)
    return rows

def reporter_names():
    path=CACHE/"reporters.json"
    if not path.exists():
        res=get_json(NAMES_URL)
        CACHE.mkdir(parents=True,exist_ok=True)
        save(path,json.dumps(res))
    res=json.loads(path.read_text())
    return {int(r["id"]):r["text"] for r in res["results"] if str(r["id"]).isdigit()}
