import argparse,random
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from minerals import MINERALS
from fetch import fetch_exports,reporter_names,CAP
from analyze import to_frame,summarize
OUT=Path(__file__).parent/"output"

def collect(minerals,years,demo):
    frames=[]
    for m in minerals:
        for y in years:
            print(m,y)
            if demo:
                frames.append(to_frame(demo_rows(m,y),m,y))
                continue
            #all codes in a group or none, a partial group would give a fake HHI
            try: got=[fetch_exports(c,y) for c in MINERALS[m]["codes"]]
            except Exception as e:
                print(f"  skipped: {e}")
                continue
            if not all(0<len(g)<CAP for g in got):
                print("  skipped: a code came back empty or cut off")
                continue
            rows=[r for g in got for r in g]
            frames.append(to_frame(rows,m,y))
    frames=[f for f in frames if not f.empty]
    return pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()

def demo_rows(m,y):
    rng=random.Random(f"{m}{y}")
    return [{"reporterCode":c,"primaryValue":rng.paretovariate(1.1)*1e6} for c in (156,36,152,180,360,842,76,124)]

def plot(res,path):
    ms=sorted(res["mineral"].unique())
    cols=3
    rows=(len(ms)+cols-1)//cols
    fig,axes=plt.subplots(rows,cols,figsize=(13,3*rows),squeeze=False,sharey=True)
    for ax,m in zip(axes.flat,ms):
        g=res[res["mineral"]==m].sort_values("year")
        ax.plot(g["year"],g["hhi"],marker="o")
        bad=g[g["incomplete"]]
        ax.scatter(bad["year"],bad["hhi"],color="red",zorder=3)
        ax.axhline(2500,ls="--",lw=0.8,color="gray")
        ax.set_title(m+(" (basket)" if MINERALS[m]["basket"] else ""),fontsize=10)
        ax.set_xticks(g["year"])
        ax.tick_params(labelsize=7)
    for ax in axes.flat[len(ms):]: ax.axis("off")
    fig.suptitle("Export concentration (HHI), UN Comtrade. red = incomplete reporting")
    fig.tight_layout()
    fig.savefig(path,dpi=140)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--years",nargs=2,type=int,default=[2019,2025],metavar=("FIRST","LAST"))
    p.add_argument("--minerals",nargs="+",choices=list(MINERALS),default=list(MINERALS))
    p.add_argument("--demo",action="store_true",help="fake data, no internet, just checks the pipeline")
    a=p.parse_args()
    OUT.mkdir(exist_ok=True)
    raw=collect(a.minerals,range(a.years[0],a.years[1]+1),a.demo)
    if raw.empty: raise SystemExit("no data pulled, check the messages above")
    res=summarize(raw)
    try: names={} if a.demo else reporter_names()
    except Exception as e:
        print(f"couldn't get country names ({e}), using codes")
        names={}
    res["top1"]=res["top1"].map(lambda c:names.get(c,str(c)))
    tag="DEMO_" if a.demo else ""
    res.round(4).to_csv(OUT/f"{tag}concentration.csv",index=False)
    plot(res,OUT/f"{tag}hhi.png")
    last=res[~res["incomplete"]].sort_values("year").groupby("mineral").tail(1).sort_values("hhi",ascending=False)
    print("\nlatest complete year per mineral:")
    print(last[["mineral","year","hhi","top1","top1_share","china_share"]].round(2).to_string(index=False))

if __name__=="__main__": main()
