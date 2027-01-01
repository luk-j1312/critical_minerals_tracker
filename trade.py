#metrics on the country-to-country data. "supply" means reported imports only, not domestic output
from analyze import CHINA,AGGREGATES,shares,summarize
WORLD=0

def routes(df):
    #importer-reported imports turned into exporter->importer routes
    d=df[(df["flow"]=="M")&(df["value"]>0)]
    d=d[(d["partner"]!=WORLD)&(d["partner"]!=d["reporter"])&~d["reporter"].isin(AGGREGATES)&~d["partner"].isin(AGGREGATES)]
    return d.rename(columns={"partner":"exporter","reporter":"importer"})[["mineral","year","exporter","importer","value"]]

def supply(df):
    #each importer's total imports per mineral-year, from its own World row
    d=df[(df["flow"]=="M")&(df["partner"]==WORLD)&(df["value"]>0)&~df["reporter"].isin(AGGREGATES)]
    return d.rename(columns={"reporter":"importer","value":"total"})[["mineral","year","importer","total"]]

def dependence(df,exporter=CHINA):
    #share of each importer's imports that comes from one exporter
    r=routes(df)
    r=r[r["exporter"]==exporter][["mineral","year","importer","value"]]
    d=supply(df).merge(r,on=["mineral","year","importer"],how="left")
    d=d[d["importer"]!=exporter]
    d["value"]=d["value"].fillna(0)
    d["share"]=d["value"]/d["total"]
    return d

def disrupt(df,exporter,cut):
    #static first-order: supply lost = share from that exporter x cut. no substitution or price response
    d=dependence(df,exporter)
    d["lost"]=d["share"]*cut
    return d.sort_values("lost",ascending=False)

def unreported(df,least=0.05):
    #exporters that importers say they buy a lot from, but that reported no exports at all (one mineral-year)
    r=routes(df)
    by=r.groupby("exporter")["value"].sum()/r["value"].sum()
    said=set(df[(df["flow"]=="X")&(df["partner"]==WORLD)&(df["value"]>0)]["reporter"])
    return by[(by>=least)&~by.index.isin(said)].sort_values(ascending=False)

def export_coverage(df):
    #exporter-reported World total over importer-reported route total (one mineral-year). well under 1 = big holes
    x=df[(df["flow"]=="X")&(df["partner"]==WORLD)&~df["reporter"].isin(AGGREGATES)]["value"].sum()
    m=routes(df)["value"].sum()
    return x/m if m else None

def mirror(df):
    #export shares and summary built from what importers report, so non-reporting exporters still show up
    r=routes(df).rename(columns={"exporter":"reporter"})
    res=summarize(r).drop(columns="incomplete")
    #completeness depends on how many importers reported, not how many exporters appear
    n=supply(df).groupby(["mineral","year"]).size().rename("n").reset_index()
    n["incomplete"]=n["n"]<0.8*n.groupby("mineral")["n"].transform("max")
    flags=n[["mineral","year","incomplete"]]
    return shares(r).merge(flags,on=["mineral","year"]),res.merge(flags,on=["mineral","year"])

def weighted(df):
    #swaps value for net weight (kg). a reporter with any row missing a weight is dropped for that mineral-year,
    #so a partial total never gets used. also returns how much of importers' value survived
    k=["mineral","year","flow","reporter"]
    full=df.groupby(k)[["value","covered"]].sum()
    full=full[full["covered"]>=0.999*full["value"]].index
    keep=df[df.set_index(k).index.isin(full)]
    total=supply(df).groupby(["mineral","year"])["total"].sum()
    kept=supply(keep).groupby(["mineral","year"])["total"].sum()
    coverage=(kept.reindex(total.index).fillna(0)/total).rename("coverage").reset_index()
    return keep.assign(value=keep["weight"]),coverage

def suspect(df):
    #share of each mineral-year's weight on routes whose USD/kg is under 1/100 of the median, likely unit errors
    r=routes(df[df["covered"]>0])
    w=routes(df.assign(value=df["weight"])[df["covered"]>0]).rename(columns={"value":"kg"})
    r=r.merge(w,on=["mineral","year","exporter","importer"])
    keys=[r["mineral"],r["year"]]
    price=r["value"]/r["kg"]
    odd=r["kg"].where(price<price.groupby(keys).transform("median")/100,0)
    return odd.groupby(keys).sum()/r["kg"].groupby(keys).sum()

def import_shares(df):
    d=supply(df)
    d["share"]=d["total"]/d.groupby(["mineral","year"])["total"].transform("sum")
    return d
