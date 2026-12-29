#export restrictions and supply shocks, 2017-2025. (year, month it took effect, text, mineral groups)
RARE=["rare_earth_metals","rare_earth_compounds","permanent_magnets"]
EVENTS=[
    (2020,1,"Indonesia bans nickel ore exports",["nickel_ores","nickel_unwrought"]),
    (2023,8,"China requires licences to export gallium and germanium",["gallium_germanium_mixed"]),
    (2023,11,"Panama's Cobre Panamá copper mine is ordered to close",["copper_ores"]),
    (2023,12,"China requires permits to export some graphite",["natural_graphite"]),
    (2023,12,"China bans export of rare earth processing technology",RARE),
    (2024,9,"China controls antimony exports",["antimony_unwrought"]),
    (2024,12,"China bans gallium, germanium and antimony exports to the US",["gallium_germanium_mixed","antimony_unwrought"]),
    (2025,2,"China controls tungsten exports",["tungsten_ores"]),
    (2025,2,"DR Congo suspends cobalt exports",["cobalt_ores","cobalt_intermediates"]),
    (2025,4,"China controls exports of some rare earths and magnets",RARE),
    (2025,10,"DR Congo replaces its cobalt suspension with quotas",["cobalt_ores","cobalt_intermediates"]),
    (2025,11,"China suspends the ban on these exports to the US",["gallium_germanium_mixed","antimony_unwrought"]),
]

def events_for(mineral): return [(y,m,text) for y,m,text,groups in EVENTS if mineral in groups]

#a yearly point sits mid-year, so year y covers y-0.5 to y+0.5
def position(year,month): return year-0.5+(month-1)/12
