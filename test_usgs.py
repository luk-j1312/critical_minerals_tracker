import unittest
import pandas as pd
from usgs import producers,hhi

def row(c,v,detail="Mine production"):
    return {"MCS chapter":"ANTIMONY","Section":"World Mine Production and Reserves","Country":c,"Statistics_detail":detail,"Year":"2024","Value":v}

D=pd.DataFrame([row("China","1,000"),row("Burma","600"),row("Other countries","400"),row("United States","W"),row("Canada","—"),
    row("World total","2,000","Mine production: rounded")])

class T(unittest.TestCase):
    def test_shares_of_world_total(self):
        d,missing=producers(D,"antimony_unwrought")
        self.assertEqual(list(d.country),["China","Myanmar","Other countries","Canada"])
        self.assertAlmostEqual(d.share.iloc[0],0.5)
        self.assertEqual(missing,["USA"])
    def test_hhi_skips_other(self):
        self.assertAlmostEqual(hhi(producers(D,"antimony_unwrought")[0]),2500+900)
    def test_lower_bound_total(self):
        d=pd.DataFrame([row("China","50"),row("World total",">200","Mine production: rounded")])
        self.assertAlmostEqual(producers(d,"antimony_unwrought")[0].share.iloc[0],0.25)
    def test_unmapped(self):
        self.assertTrue(producers(D,"permanent_magnets")[0].empty)

if __name__=="__main__": unittest.main()
