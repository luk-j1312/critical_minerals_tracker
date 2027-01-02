import pandas as pd
CHINA=156
AGGREGATES={97} #EU total, would double count members

def to_frame(rows,mineral,year):
    out=[{"mineral":mineral,"year":year,"reporter":int(r["reporterCode"]),"value":float(r.get("primaryValue") or 0)}
        for r in rows if int(r["reporterCode"]) not in AGGREGATES]
    return pd.DataFrame(out,columns=["mineral","year","reporter","value"])

def shares(df):
    #each reporter's share of export value per mineral-year
    g=df[df["value"]>0].groupby(["mineral","year","reporter"],as_index=False)["value"].sum()
    g["share"]=g["value"]/g.groupby(["mineral","year"])["value"].transform("sum")
    return g

def with_gaps(d,years):
    #every country gets every year, NaN where it didn't report, so line charts break instead of bridging the gap
    w=d.pivot(index="year",columns="country",values="share").reindex(years)
    w.index.name="year"
    return w.reset_index().melt(id_vars="year",var_name="country",value_name="share")

def risk_rank(summary,year,china_weight=0.5):
    #0-100 score for one year: blend of export concentration (HHI/100) and China's share (%). a rough screen, not a forecast
    d=summary[summary["year"]==year].copy()
    d["score"]=(1-china_weight)*d["hhi"]/100+china_weight*d["china_share"]*100
    return d.sort_values("score",ascending=False).reset_index(drop=True)

def spread(values,gap):
    #nudges label heights up until each is at least gap from the one below. keeps the input order
    out=list(values)
    last=None
    for i in sorted(range(len(out)),key=lambda i:out[i]):
        if last is not None: out[i]=max(out[i],last+gap)
        last=out[i]
    return out

def label_layout(values,line_px=18,base=420):
    #chart height, y-axis top and label heights such that every end label stays inside the chart
    height=max(base,100+20*len(values))
    top=ceiling=max(max(values),0.01)*1.08
    for _ in range(30):
        gap=ceiling*line_px/(height-100)
        heights=spread(values,gap)
        ceiling=max(top,max(heights)+gap)
    return height,ceiling,spread(values,ceiling*line_px/(height-100))

def summarize(df):
    #one row per mineral-year. HHI on 0-10000 scale from export value shares
    out=[]
    df=df[df["value"]>0]
    for (m,y),g in df.groupby(["mineral","year"]):
        by=g.groupby("reporter")["value"].sum().sort_values(ascending=False)
        share=by/by.sum()
        out.append({"mineral":m,"year":y,"hhi":((share*100)**2).sum(),"top1":int(by.index[0]),
            "top1_share":share.iloc[0],"top3_share":share.iloc[:3].sum(),
            "china_share":share.get(CHINA,0.0),"world_usd":by.sum(),"n_reporters":len(by)})
    res=pd.DataFrame(out)
    if res.empty: return res
    #flag years where lots of countries haven't reported yet
    res["incomplete"]=res["n_reporters"]<0.8*res.groupby("mineral")["n_reporters"].transform("max")
    return res
