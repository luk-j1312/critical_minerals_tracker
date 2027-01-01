import unittest
import pandas as pd
from trade import routes,supply,dependence,disrupt,import_shares,unreported,export_coverage,mirror,weighted,suspect

#country 1 buys 100: 60 from China, 40 from 36. country 2 buys 300, none from China
DF=pd.DataFrame([("M",1,0,100),("M",1,156,60),("M",1,36,40),("M",2,0,300),("M",2,36,300),
    ("M",97,0,999),("M",97,156,999),("X",36,1,55)],columns=["flow","reporter","partner","value"]).assign(mineral="x",year=2023)

class T(unittest.TestCase):
    def test_routes_skip_world_eu_and_exports(self):
        self.assertEqual(sorted(zip(routes(DF).exporter,routes(DF).importer)),[(36,1),(36,2),(156,1)])
    def test_supply(self):
        self.assertEqual(list(supply(DF).total),[100,300])
    def test_dependence(self):
        d=dependence(DF).set_index("importer")
        self.assertAlmostEqual(d.share[1],0.6)
        self.assertEqual(d.share[2],0)
    def test_disrupt(self):
        d=disrupt(DF,36,0.5)
        self.assertEqual(list(d.importer),[2,1])
        self.assertAlmostEqual(d.lost.iloc[0],0.5)
        self.assertAlmostEqual(d.lost.iloc[1],0.2)
    def test_unreported(self):
        #36 sells 340 of 400 and reports world exports, 156 sells 60 and doesn't
        d=pd.concat([DF,pd.DataFrame([("X",36,0,340)],columns=["flow","reporter","partner","value"])])
        u=unreported(d)
        self.assertEqual(list(u.index),[156])
        self.assertAlmostEqual(u[156],0.15)
    def test_export_coverage(self):
        d=pd.concat([DF,pd.DataFrame([("X",36,0,100)],columns=["flow","reporter","partner","value"])])
        self.assertAlmostEqual(export_coverage(d),0.25)
    def test_mirror(self):
        #36 sold 340 according to importers 1 and 2, China 60. what exporters say is ignored
        sh,res=mirror(DF)
        self.assertEqual(list(sh.reporter),[36,156])
        self.assertAlmostEqual(sh.share.iloc[0],0.85)
        self.assertAlmostEqual(res.china_share.iloc[0],0.15)
        self.assertAlmostEqual(res.hhi.iloc[0],85**2+15**2)
        self.assertFalse(res.incomplete.iloc[0])
    def test_weighted(self):
        #importer 2 (value 300) has a row without a weight so it drops out, importer 1 (value 100) stays
        d=DF.assign(weight=DF.value*2,covered=DF.value)
        d.loc[(d.reporter==2)&(d.partner==36),["weight","covered"]]=0
        w,cov=weighted(d)
        self.assertEqual(sorted(supply(w).importer),[1])
        self.assertEqual(list(supply(w).total),[200])
        self.assertAlmostEqual(cov.coverage.iloc[0],0.25)
    def test_suspect(self):
        #three routes at 1 USD/kg-ish and one 1000x heavier than its price allows
        d=pd.DataFrame([("M",1,p,10,w) for p,w in [(2,10),(3,10),(4,10),(5,10000)]],columns=["flow","reporter","partner","value","weight"])
        d=d.assign(covered=d.value,mineral="x",year=2023)
        self.assertAlmostEqual(suspect(d).iloc[0],10000/10030)
    def test_import_shares(self):
        self.assertEqual(list(import_shares(DF).share),[0.25,0.75])

if __name__=="__main__": unittest.main()
