#HS6 codes per mineral group. basket=True means the code also holds other stuff
MINERALS={
    "natural_graphite":{"codes":["250410","250490"],"basket":False},
    "lithium_chemicals":{"codes":["283691","282520"],"basket":False},
    "cobalt_ores":{"codes":["260500"],"basket":False},
    "cobalt_intermediates":{"codes":["810520"],"basket":True},
    "nickel_ores":{"codes":["260400"],"basket":False},
    "nickel_unwrought":{"codes":["750210"],"basket":False},
    "rare_earth_metals":{"codes":["280530"],"basket":True},
    "rare_earth_compounds":{"codes":["284610","284690"],"basket":True},
    "permanent_magnets":{"codes":["850511"],"basket":False},
    "antimony_unwrought":{"codes":["811010"],"basket":False},
    "tungsten_ores":{"codes":["261100"],"basket":False},
    "copper_ores":{"codes":["260300"],"basket":False},
    "copper_cathodes":{"codes":["740311"],"basket":False},
    "gallium_germanium_mixed":{"codes":["811292"],"basket":True},
}
#811292 is gallium/germanium mixed with vanadium, indium, niobium etc, so it is NOT a gallium or germanium HHI
#its contents also changed in HS 2022 (hafnium and rhenium got their own codes), so 2021->2022 is a break
