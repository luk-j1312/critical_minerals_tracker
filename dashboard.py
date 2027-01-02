from pathlib import Path
import json,hashlib,datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from minerals import MINERALS
from fetch import get_json,save,CACHE
from analyze import CHINA,with_gaps,risk_rank,label_layout
import usgs
from events import events_for,position
from trade import routes,supply,dependence,disrupt,import_shares,unreported,export_coverage,mirror,weighted,suspect
OUT=Path(__file__).parent/"output"
SHORT={156:"China",842:"USA",410:"South Korea",490:"Other Asia (mostly Taiwan)",344:"Hong Kong",180:"DR Congo",643:"Russia",
    834:"Tanzania",704:"Vietnam",68:"Bolivia",826:"United Kingdom",757:"Switzerland",699:"India",251:"France",579:"Norway",418:"Laos",408:"North Korea"}
#picked colours, everyone else gets a random one that stays the same between runs
COLORS={"China":"#d62728","USA":"#1f4fd1","Japan":"#ffffff","Russia":"#001f5b","Germany":"#e6b800","India":"#7b4a21",
    "South Korea":"#8ecdf7","Poland":"#909090","Türkiye":"#8b0000","United Kingdom":"#0077a8","Austria":"#ff7f7f",
    "Australia":"#ff8c00","Other Asia (mostly Taiwan)":"#90e090","Brazil":"#0b5d1e","North Korea":"#05082b"}
EDGE="#555" #outline so white and pale colours still show

def label(m): return m.replace("_"," ").capitalize()+(" (basket)" if MINERALS[m]["basket"] else "")

@st.cache_data
def load(name,stamp): return pd.read_csv(OUT/name)

def read(name): return load(name,(OUT/name).stat().st_mtime) if (OUT/name).exists() else None

@st.cache_data
def countries():
    path=CACHE/"partners.json"
    CACHE.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        res=get_json("https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json")
        save(path,json.dumps(res))
    names,iso={},{}
    for r in json.loads(path.read_text())["results"]:
        low={k.lower():v for k,v in r.items()}
        if not str(low["id"]).isdigit(): continue
        c=int(low["id"])
        names[c],iso[c]=low["text"],low.get("partnercodeisoalpha3")
    names.update(SHORT)
    iso[490]="TWN" #comtrade's 'Other Asia' is mostly Taiwan but has a placeholder code
    iso[839]=iso[899]=None #not real places
    return names,iso

@st.cache_data
def mirrored(stamp): return mirror(load("trade.csv",stamp))

@st.cache_data
def by_weight(stamp):
    #mineral-years where under 90% of import value has weights are left out altogether
    raw=load("trade.csv",stamp)
    w,cov=weighted(raw)
    w=w.merge(cov[cov["coverage"]>=0.9][["mineral","year"]],on=["mineral","year"])
    sh,res=mirror(w)
    #reporting completeness is judged on all importers, not just those with weights
    flags=mirror(raw)[1][["mineral","year","incomplete"]]
    sh,res=[d.drop(columns="incomplete").merge(flags,on=["mineral","year"]) for d in (sh,res)]
    return w,sh,res,cov,suspect(raw)

def name(c): return NAMES.get(c,f"code {c}")

def color(c): return COLORS.get(c) or "#"+hashlib.md5(c.encode()).hexdigest()[:6]

def shade(fig,years):
    for yy in years: fig.add_vrect(x0=yy-0.5,x1=yy+0.5,fillcolor="#999",opacity=0.15,line_width=0,annotation_text="incomplete")

def dark(fig):
    #dark plot area so the lines stand out. pale marker outline keeps the navy ones visible
    fig.update_layout(plot_bgcolor="#111418")
    fig.update_xaxes(gridcolor="#4a4f57")
    fig.update_yaxes(gridcolor="#4a4f57",zerolinecolor="#777")
    fig.update_traces(line_width=3,marker=dict(size=8,line=dict(color="#ddd",width=1)))
    fig.update_annotations(font_color="#ddd")

SYMBOLS=["circle","square","diamond","triangle-up","x","star","cross","triangle-down","pentagon","hourglass"]
DASHES=["solid","dash","dot","dashdot","longdash","longdashdot"]

def identify(fig,years):
    #colours alone can look alike, so each line also gets its own marker shape and its name at the end
    ends=[]
    for i,tr in enumerate(fig.data):
        tr.marker.symbol=SYMBOLS[i%len(SYMBOLS)]
        tr.marker.size=10
        seen=[(x,v) for x,v in zip(tr.x,tr.y) if pd.notna(v)]
        if seen: ends.append((*seen[-1],tr.name,tr.line.color))
    if not ends: return
    height,ceiling,heights=label_layout([e[1] for e in ends])
    #the tallest line might end lower than it peaks
    ceiling=max(ceiling,1.08*max(v for tr in fig.data for v in tr.y if pd.notna(v)))
    fig.update_layout(height=height)
    fig.update_yaxes(range=[-0.02*ceiling,ceiling])
    for (x,v,text,col),h in zip(ends,heights):
        fig.add_annotation(x=x,y=v,ax=x+0.4,ay=h,axref="x",ayref="y",text=text,xanchor="left",showarrow=True,arrowhead=0,
            arrowwidth=1.5,arrowcolor=col,standoff=7,font=dict(color="#eee",size=12))
    #room on the right for the names
    fig.update_xaxes(range=[min(years)-0.4,max(years)+2.3],tickvals=list(years))

def mark(fig,m):
    for i,(yy,mm,_) in enumerate(events_for(m),1):
        fig.add_vline(x=position(yy,mm),line=dict(color="#ffd166",width=1.5,dash="dot"),annotation_text=str(i),annotation_position="bottom right")

def event_key(m):
    found=events_for(m)
    if found: st.markdown("\n".join(f"{i}. **{datetime.date(y,mm,1):%b %Y}**: {text}" for i,(y,mm,text) in enumerate(found,1)))
    else: st.caption("No policy events marked for this mineral.")

def flag(bad,y):
    if bad: st.warning(f"{y} is an incomplete reporting year. Missing countries are absent, not zero, so shares can be off.",icon=":material/warning:")

def bars(d,col,title,fmt=".1%"):
    #ranked and named, coloured by country
    d=d.head(12).iloc[::-1]
    fig=go.Figure(go.Bar(x=d[col],y=d["country"],orientation="h",marker=dict(color=[color(c) for c in d["country"]],line=dict(color=EDGE,width=1)),
        text=[format(v,fmt) for v in d[col]],textposition="outside",cliponaxis=False,hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_layout(title=title,height=480,margin=dict(l=0,r=50,t=40,b=0),xaxis=dict(visible=False))
    st.plotly_chart(fig,alt=title)

st.set_page_config(page_title="Critical minerals",layout="wide")
st.title("Who controls critical mineral trade?")
shares,summary,trade=read("shares.csv"),read("summary.csv"),read("trade.csv")
if shares is None:
    st.error("No data yet. Run: python pull.py")
    st.stop()
NAMES,ISO=countries()

with st.sidebar:
    m=st.selectbox("Mineral",list(MINERALS),format_func=label)
    with st.expander("Advanced"):
        basis,weight,raw="Exporters",False,trade
        if trade is not None and "weight" in trade.columns:
            weight=st.radio("Measure",["Value","Weight"],format_func=lambda v:"Value (USD)" if v=="Value" else "Net weight",
                help="Weight takes price swings out, but some importers don't report it.")=="Weight"
        if weight:
            basis="Importers"
            trade,shares,summary,cov,odd=by_weight((OUT/"trade.csv").stat().st_mtime)
            dropped=cov[(cov["mineral"]==m)&(cov["coverage"]<0.9)]["year"]
            st.caption("Weight always uses importers' reports."+(f" Left out for too few weights: {', '.join(map(str,dropped))}." if len(dropped) else ""))
        elif trade is not None:
            basis=st.radio("Export shares based on",["Importers","Exporters"],format_func=lambda b:f"{b}' reports",
                help="Importers' reports catch exporters that don't report. Exporters' reports are their own declared figures.")
        if basis=="Importers" and not weight: shares,summary=mirrored((OUT/"trade.csv").stat().st_mtime)
    ys=sorted(shares[shares["mineral"]==m]["year"].unique())
    full=shares[(shares["mineral"]==m)&~shares["incomplete"]]["year"]
    y=st.select_slider("Year",ys,value=full.max() if len(full) else ys[-1]) if ys else None
    if MINERALS[m]["basket"]: st.info("Basket code: also contains other materials, so read it as a rough guide.")
    if m=="gallium_germanium_mixed": st.info("HS 811292 mixes gallium and germanium with other metals. Its contents changed in 2022.")
    st.caption(f"Source: UN Comtrade, {'net weight' if weight else 'trade value in USD'}, export shares from {basis.lower()}' reports. Trade shares, not mine or refinery production.")

#stop in the main area, not the sidebar, so the page explains itself instead of going blank
if y is None:
    if weight: st.info(f"{label(m)} has no year where weights cover at least 90% of import value. Switch Measure to Value (USD) under Advanced in the sidebar.")
    else: st.info(f"No complete data for {label(m)}.")
    st.stop()

bad_x=bool(shares[(shares["mineral"]==m)&(shares["year"]==y)]["incomplete"].any())
t=None
if trade is not None:
    tm=trade[trade["mineral"]==m]
    t=tm[tm["year"]==y]
    n=supply(raw[raw["mineral"]==m]).groupby("year").size()
    bad_m=bool(n.get(y,0)<0.8*n.max()) if len(n) else False

if weight:
    c=cov[(cov["mineral"]==m)&(cov["year"]==y)]["coverage"]
    if len(c) and c.iloc[0]<0.995: st.warning(f"Weight figures for {y} cover {c.iloc[0]:.0%} of reported import value. Importers with missing weights are left out.",icon=":material/warning:")
    if odd.get((m,y),0)>0.1: st.warning(f"{odd[(m,y)]:.0%} of the {y} weight comes from routes that look far too heavy for their price, probably reporting errors. Don't rely on weight figures for this year; compare with Value.",icon=":material/error:")

tab_over,tab_map,tab_route,tab_china,tab_cut,tab_prod,tab_heat,tab_cover=st.tabs(["Overview","World map","Trade routes","China dependence","Disruption","Production vs exports","Risk ranking","Data coverage"])

def need_trade():
    if t is None: st.info("Run python pull_trade.py to get country-to-country data.")
    elif t.empty: st.warning("No complete country-to-country data for this mineral and year, see Coverage.")
    else: return False
    return True

with tab_over:
    d=shares[shares["mineral"]==m].assign(country=lambda d:d["reporter"].map(name))
    s=summary[summary["mineral"]==m].set_index("year")
    flag(bad_x,y)
    gone=unreported(t) if basis=="Exporters" and t is not None and len(t) else []
    if len(gone): st.warning(f"The export figures below leave out {', '.join(f'{name(k)} ({v:.0%} of reported imports)' for k,v in gone.items())}: no exports reported for {y}. Treat the top exporter and shares with caution.",icon=":material/warning:")
    xcov=export_coverage(t) if basis=="Exporters" and t is not None and len(t) else None
    if xcov is not None and xcov<0.5: st.warning(f"Exporters' own reports for {y} add up to only {xcov:.0%} of what importers say they bought, so the export shares below may be badly wrong.",icon=":material/error:")
    now=s.loc[y]
    first=s[~s["incomplete"]].index.min()
    #change since the first complete year, only when there is an earlier one to compare to
    old=s.loc[first] if pd.notna(first) and first<y else None
    a,b,c=st.columns(3)
    a.metric(f"Top exporter: {name(now['top1'])}",f"{now['top1_share']:.0%}")
    b.metric("China's export share",f"{now['china_share']:.0%}",None if old is None else f"{(now['china_share']-old['china_share'])*100:+.0f} points since {first}",delta_color="off")
    c.metric("Concentration (HHI)",f"{now['hhi']:,.0f}",None if old is None else f"{now['hhi']-old['hhi']:+,.0f} since {first}",delta_color="off")
    top=list(d[d["year"]==y].nlargest(5,"share")["country"])
    fig=px.line(with_gaps(d[d["country"].isin(top)],s.index if t is None else n.index),x="year",y="share",color="country",markers=True,
        color_discrete_map={k:color(k) for k in top},category_orders={"country":top})
    shade(fig,s[s["incomplete"]].index)
    mark(fig,m)
    dark(fig)
    fig.update_layout(title=f"Export share over time, top 5 exporters of {y}",height=420,yaxis=dict(tickformat=".0%",title="export share",rangemode="tozero"),xaxis=dict(dtick=1))
    identify(fig,s.index if t is None else n.index)
    st.plotly_chart(fig,alt=f"Export share over time for {label(m)}")
    event_key(m)
    late=[str(k) for k in s[s["incomplete"]].index]
    late_m=[] if trade is None else [str(k) for k,v in n.items() if v<0.8*n.max()]
    with st.expander("Caveats"):
        st.markdown(f"""
- **Incomplete years for this mineral:** export shares: {", ".join(late) or "none flagged"}; import data: {", ".join(late_m) or "none flagged"}. The flag is a rough rule (under 80% of the most reporters in any year), so an unflagged year can still have gaps.
- **Trade, not production:** shares are of export or import value in USD, or of net weight if selected. Domestic use is invisible, re-exports and transit hubs are included, and price swings move shares.
- **Who reported:** with importers' reports (the default), sales to countries that didn't report are missing, and values include shipping and insurance, so the seller's figure is usually lower. With exporters' reports, a producer that didn't report is left out completely. Missing is never the same as zero.
- **Weight:** gross net weight of the product, not contained metal, and codes within a group are added together. Some weights are Comtrade estimates or reporting errors. Importers without weights are left out, and years under 90% coverage are dropped.
- **Basket codes:** minerals marked (basket) include other materials.
- **Codes and events:** the HS codes and policy event dates haven't been checked against official sources. An event next to a change doesn't show it caused it.
""")

with tab_map:
    side=st.segmented_control("Show",["Exporters","Importers"],default="Exporters") or "Exporters"
    g=None
    if side=="Exporters":
        g,bad=shares[(shares["mineral"]==m)&(shares["year"]==y)][["reporter","share"]].rename(columns={"reporter":"code"}),bad_x
    elif not need_trade():
        g,bad=import_shares(t)[["importer","share"]].rename(columns={"importer":"code"}),bad_m
    if g is not None and len(g):
        flag(bad,y)
        g=g.sort_values("share",ascending=False).assign(country=lambda d:d["code"].map(name),iso3=lambda d:d["code"].map(ISO))
        word=side[:-1].lower()+" share"
        left,right=st.columns([3,2])
        with left:
            fig=px.choropleth(g,locations="iso3",color="share",hover_name="country",hover_data={"share":":.1%","iso3":False},
                color_continuous_scale=px.colors.sequential.Blues[:6],range_color=(0,g["share"].max()),projection="natural earth")
            top=g.head(6)
            fig.add_trace(go.Scattergeo(locations=top["iso3"],text=[f"<b>{c}</b> {s:.0%}" for c,s in zip(top["country"],top["share"])],
                mode="markers+text",textposition=["top center","bottom center"]*(len(top)//2)+["top center"]*(len(top)%2),marker=dict(size=9,color=[color(c) for c in top["country"]],line=dict(color=EDGE,width=1)),textfont=dict(color="#111",size=13),hoverinfo="skip",showlegend=False))
            fig.update_geos(showcountries=True,countrycolor="#999",showland=True,landcolor="#eee",projection_rotation=dict(lon=0),center=dict(lon=0,lat=0))
            fig.update_layout(height=480,margin=dict(l=0,r=0,t=10,b=0),coloraxis_colorbar=dict(title=word,tickformat=".0%",orientation="h",y=-0.1))
            st.plotly_chart(fig,alt=f"World map of {word} for {label(m)} in {y}")
        with right: bars(g,"share",f"Top {word}s, {y}"+(" (incomplete)" if bad else ""))
        st.caption("The six largest are named on the map. Unspecified areas appear only in the bar chart. 'Other Asia' is drawn on Taiwan.")

with tab_route:
    if not need_trade():
        flag(bad_m,y)
        r=routes(t).sort_values("value",ascending=False)
        k=st.slider("Number of routes",5,30,15)
        top=r.head(k).assign(a=lambda d:d["exporter"].map(name),b=lambda d:d["importer"].map(name))
        fig=go.Figure()
        dash={e:DASHES[i%len(DASHES)] for i,e in enumerate(dict.fromkeys(top["a"]))}
        listed=set()
        for row in top.itertuples():
            #pale colours get a solid dark band behind them, so their dashes read on the grey land
            r_,g_,b_=bytes.fromhex(color(row.a)[1:])
            if 0.299*r_+0.587*g_+0.114*b_>150:
                fig.add_trace(go.Scattergeo(locations=[ISO.get(row.exporter),ISO.get(row.importer)],mode="lines",legendgroup=row.a,showlegend=False,hoverinfo="skip",
                    line=dict(width=4+9*row.value/top["value"].max(),color="#333")))
            fig.add_trace(go.Scattergeo(locations=[ISO.get(row.exporter),ISO.get(row.importer)],mode="lines+markers+text",text=[row.a,row.b],
                textposition="top center",textfont=dict(color="#000",size=13),line=dict(width=2+9*row.value/top["value"].max(),color=color(row.a),dash=dash[row.a]),name=row.a,legendgroup=row.a,
                opacity=0.95,marker=dict(size=5,color="#333"),hovertemplate=f"{row.a} to {row.b}: "+(f"{row.value/1e3:,.0f} t" if weight else f"${row.value/1e6:,.1f}m")+"<extra></extra>",showlegend=row.a not in listed))
            listed.add(row.a)
        fig.update_geos(projection_type="natural earth",showcountries=True,countrycolor="#bbb",showland=True,landcolor="#cfd4da")
        fig.update_layout(title=f"Largest routes, {y}. Colour and line pattern = exporter. Thicker ~ more {'weight' if weight else 'value'}",height=600,margin=dict(l=0,r=0,t=40,b=80),legend=dict(title="Exporter",orientation="h",y=-0.06,yanchor="top",itemwidth=60,bgcolor="#a9afb7",font=dict(color="#000"),title_font=dict(color="#000")))
        st.plotly_chart(fig,alt="Map of the largest trade routes")
        hidden=[f"{v.a} to {v.b}" for v in top.itertuples() if not (ISO.get(v.exporter) and ISO.get(v.importer))]
        if hidden: st.caption(f"Not on the map (no location): {', '.join(hidden)}. They are still in the chart below.")
        #exporters on the left, importers on the right, so a country can be on both sides
        a,b=list(dict.fromkeys(top["a"])),list(dict.fromkeys(top["b"]))
        fig=go.Figure(go.Sankey(node=dict(label=a+b,pad=14,line=dict(color=EDGE,width=1),color=[color(c) for c in a+b]),
            link=dict(line=dict(color="#999",width=0.5),source=[a.index(v) for v in top["a"]],target=[len(a)+b.index(v) for v in top["b"]],value=top["value"],color=["rgba({},{},{},0.4)".format(*bytes.fromhex(color(v)[1:])) for v in top["a"]])))
        fig.update_layout(title=f"Exporter to importer, {y}: {top['value'].sum()/r['value'].sum():.0%} of reported route {'weight' if weight else 'value'}",height=560,font=dict(size=13))
        fig.update_traces(valuesuffix=" kg" if weight else " USD")
        st.plotly_chart(fig,alt="Sankey of top exporters to importers")
        st.caption("Routes are as reported by the importer. Exporters' own figures often differ.")

with tab_china:
    if not need_trade():
        d=dependence(tm).assign(country=lambda d:d["importer"].map(name))
        big=d[d["year"]==y].sort_values("total",ascending=False).head(12)
        flag(bad_m,y)
        pick=st.multiselect("Importers",sorted(d["country"].unique()),default=list(big["country"].head(5)))
        fig=px.line(with_gaps(d[d["country"].isin(pick)],n.index),x="year",y="share",color="country",markers=True,color_discrete_map={k:color(k) for k in pick})
        shade(fig,n[n<0.8*n.max()].index)
        mark(fig,m)
        dark(fig)
        fig.update_layout(title="China's share of each importer's imports",height=420,yaxis=dict(tickformat=".0%",title="share from China",rangemode="tozero"),xaxis=dict(dtick=1))
        identify(fig,n.index)
        st.plotly_chart(fig,alt="China share of imports over time")
        st.caption("A gap in a line means that importer did not report that year.")
        event_key(m)
        bars(big.sort_values("share",ascending=False),"share",f"Share from China, 12 largest importers, {y}")

with tab_cut:
    if not need_trade():
        flag(bad_m,y)
        order=routes(t).groupby("exporter")["value"].sum().sort_values(ascending=False)
        if len(order):
            who=st.selectbox("Cut exports from",list(order.index),format_func=name)
            cut=st.slider("Cut by %",0,100,50)/100
            d=disrupt(t,who,cut)
            if st.toggle("Only importers with at least 1% of world imports",value=True): d=d[d["total"]>=0.01*d["total"].sum()]
            bars(d.assign(country=d["importer"].map(name)),"lost",f"Share of imports lost, {y}")
            st.caption("Static first-order estimate: no substitution, stockpiles or price response. Imports only, so domestic production is not counted.")

with tab_prod:
    if not usgs.PATH.exists(): st.info(f"Put the USGS file at {usgs.PATH}")
    elif m not in usgs.MAP: st.info("USGS has no comparable production figures for this group.")
    else:
        u=usgs.load()
        yr=st.segmented_control("Comparison year",[2024,2025],default=2024) or 2024
        res_view=st.toggle("Show reserves (2025) instead of production")
        p,missing=usgs.producers(u,m,yr,res_view)
        x=shares[(shares["mineral"]==m)&(shares["year"]==yr)]
        what="reserves" if res_view else f"{usgs.MAP[m][1].lower()} production"
        if p.empty: st.warning(f"USGS gives no {what} figures for this.")
        else:
            if len(x): flag(bool(x["incomplete"].any()),yr)
            left,right=st.columns(2)
            with left:
                st.metric(f"HHI of {what}",f"{usgs.hhi(p):,.0f}")
                bars(p,"share",f"Share of world {what}, {2025 if res_view else yr}")
            with right:
                if len(x):
                    st.metric("HHI of exports",f"{((x['share']*100)**2).sum():,.0f}")
                    bars(x.sort_values("share",ascending=False).assign(country=x["reporter"].map(name)),"share",f"Share of world exports, {yr}")
                else: st.warning("No complete export data for that year.")
            note="USGS Mineral Commodity Summaries 2026. 2025 figures are estimates. "+("Production is usually contained metal or mineral, while export weight is the whole traded product." if weight else "Production is in tonnes, exports in USD.")+" The traded product is often a later processing stage than the mine."
            if p["country"].eq("Other countries").any(): note+=" HHI leaves out 'Other countries', so it is a slight underestimate."
            if res_view and u[u["MCS chapter"].eq(usgs.MAP[m][0])&u["Statistics_detail"].str.startswith("Reserves",na=False)&u["Country"].eq("World total")]["Value"].str.startswith(">").any():
                note+=" The world reserve total is a lower bound, so these shares and HHI are upper estimates."
            if missing: note+=f" No figure for: {', '.join(missing)}."
            st.caption(note)

with tab_heat:
    st.subheader(f"Supply risk ranking, {y}")
    w=st.slider("How much China's share counts in the score (%)",0,100,50,help="The rest of the score is export concentration (HHI).")/100
    u=usgs.load() if usgs.PATH.exists() else None
    rows=[]
    for i,v in enumerate(risk_rank(summary,y,w).itertuples(),1):
        notes=[]
        if v.incomplete: notes.append("incomplete")
        if weight and odd.get((v.mineral,y),0)>0.1: notes.append("suspect weights")
        if basis=="Exporters" and trade is not None:
            part=trade[(trade["mineral"]==v.mineral)&(trade["year"]==y)]
            if len(part) and (export_coverage(part) or 1)<0.5: notes.append("export data very partial")
        p=usgs.producers(u,v.mineral,2024)[0] if u is not None else []
        rows.append({"Rank":i,"Mineral":label(v.mineral),"Score":round(v.score),"Export HHI":round(v.hhi),"Top exporter":name(v.top1),
            "Top share %":round(v.top1_share*100),"China share %":round(v.china_share*100),
            "Production HHI":round(usgs.hhi(p)) if len(p) else None,"Notes":", ".join(notes)})
    st.dataframe(pd.DataFrame(rows),hide_index=True,height=35*len(rows)+38,column_config={"Score":st.column_config.ProgressColumn(min_value=0,max_value=100,format="%d",width="small")})
    absent=[label(k) for k in MINERALS if k not in set(summary[summary["year"]==y]["mineral"])]
    if absent: st.caption(f"Not ranked, no usable data for {y}: {', '.join(absent)}.")
    st.caption("A rough screen of how concentrated trade is, not a forecast of disruption. It ignores substitutes, stockpiles, demand and domestic production. Production HHI (USGS, 2024) is shown for context and is not in the score; None means USGS has no comparable figure.")
    st.subheader("Concentration over time")
    order=[k for k in MINERALS if k in set(summary["mineral"])]
    hhi=summary.pivot(index="mineral",columns="year",values="hhi").reindex(order)
    bad=summary.pivot(index="mineral",columns="year",values="incomplete").reindex(order)
    text=[[("" if pd.isna(v) else f"{v:.0f}"+("*" if b==True else "")+("!" if weight and odd.get((k,c),0)>0.1 else "")) for c,v,b in zip(hhi.columns,vr,br)] for k,vr,br in zip(order,hhi.values,bad.values)]
    fig=px.imshow(hhi.values,x=[str(c) for c in hhi.columns],y=[label(k) for k in order],color_continuous_scale="Blues",zmin=0,zmax=10000,aspect="auto")
    fig.update_traces(text=text,texttemplate="%{text}",hovertemplate="%{y}, %{x}<br>HHI %{text}<extra></extra>")
    fig.update_layout(title="Export concentration (HHI, 0-10000). * = incomplete reporting year"+(", ! = suspect weights" if weight else ""),height=600)
    st.plotly_chart(fig,alt="Heatmap of export concentration by mineral and year")
    st.caption("Above 2500 is usually called highly concentrated.")

with tab_cover:
    st.write("A mineral-year is used only if every code in its group is complete. Importer-based shares use the country to country pull.")
    if weight:
        st.subheader("Share of import value that has weights")
        st.dataframe(cov.pivot(index="mineral",columns="year",values="coverage").style.format("{:.0%}",na_rep=""))
    for f,title in [("coverage.csv","Exports to World"),("coverage_trade.csv","Country to country, imports and exports")]:
        c=read(f)
        if c is None: continue
        st.subheader(title)
        st.dataframe(c.assign(mineral=c["mineral"].map(label)).pivot(index=["mineral","code","flow"],columns="year",values="status"))
