import unittest
from analyze import to_frame,summarize,shares,with_gaps,risk_rank,spread,label_layout

def rows(d): return [{"reporterCode":k,"primaryValue":v} for k,v in d.items()]

class T(unittest.TestCase):
    def test_monopoly(self):
        r=summarize(to_frame(rows({156:100}),"x",2023))
        self.assertAlmostEqual(r.hhi[0],10000)
        self.assertAlmostEqual(r.china_share[0],1)
    def test_two_equal_and_eu_dropped(self):
        r=summarize(to_frame(rows({36:50,152:50,97:999}),"x",2023))
        self.assertAlmostEqual(r.hhi[0],5000)
        self.assertEqual(r.china_share[0],0)
    def test_multi_code_sums_by_country(self):
        r=summarize(to_frame(rows({156:30})+rows({156:30,36:40}),"x",2023))
        self.assertAlmostEqual(r.top1_share[0],0.6)
    def test_incomplete_flag(self):
        import pandas as pd
        df=pd.concat([to_frame(rows({i:1 for i in range(100,110)}),"x",2023),to_frame(rows({100:1}),"x",2024)])
        self.assertEqual(list(summarize(df).incomplete),[False,True])
    def test_shares(self):
        r=shares(to_frame(rows({156:30})+rows({156:30,36:40}),"x",2023))
        self.assertEqual(list(r.reporter),[36,156])
        self.assertAlmostEqual(r.share[0],0.4)
        self.assertAlmostEqual(r.share[1],0.6)
    def test_risk_rank(self):
        import pandas as pd
        s=pd.DataFrame({"mineral":["a","b","c"],"year":[2024,2024,2023],"hhi":[6000,2000,9000],"china_share":[0.0,0.8,1.0]})
        r=risk_rank(s,2024)
        self.assertEqual(list(r.mineral),["b","a"])
        self.assertEqual(list(r.score),[50,30])
        self.assertEqual(list(risk_rank(s,2024,0).mineral),["a","b"])
    def test_spread(self):
        self.assertEqual(spread([10,2,3],2),[10,2,4])
        self.assertEqual(spread([5,5,5],1),[5,6,7])
        self.assertEqual(spread([],1),[])
    def test_label_layout(self):
        for values in ([0.9,0.5],[0.9]*5,[i/100 for i in range(60)],[0,0,0]):
            height,top,ys=label_layout(values)
            self.assertLess(max(ys),top)
            s=sorted(ys)
            self.assertTrue(all(b-a>=top*17/(height-100) for a,b in zip(s,s[1:])))
        self.assertGreater(label_layout([0.5]*60)[0],420)
    def test_gaps(self):
        import pandas as pd
        d=pd.DataFrame({"year":[2017,2019],"country":["A","A"],"share":[0.2,0.4]})
        g=with_gaps(d,[2017,2018,2019])
        self.assertEqual(list(g.year),[2017,2018,2019])
        self.assertTrue(pd.isna(g.share[1]))
    def test_empty(self):
        self.assertTrue(summarize(to_frame([],"x",2023)).empty)

if __name__=="__main__": unittest.main()
