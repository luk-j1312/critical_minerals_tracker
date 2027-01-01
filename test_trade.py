import unittest
import pandas as pd
from trade import routes,supply,dependence,disrupt,import_shares,unreported,export_coverage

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
    def test_import_shares(self):
        self.assertEqual(list(import_shares(DF).share),[0.25,0.75])

if __name__=="__main__": unittest.main()
