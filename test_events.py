import unittest
from events import EVENTS,events_for,position
from minerals import MINERALS

class T(unittest.TestCase):
    def test_position(self):
        self.assertAlmostEqual(position(2020,1),2019.5)
        self.assertAlmostEqual(position(2023,7),2023)
    def test_filter(self):
        self.assertEqual([e[:2] for e in events_for("tungsten_ores")],[(2025,2)])
        self.assertEqual(events_for("lithium_chemicals"),[])
    def test_groups_exist(self):
        self.assertTrue(all(g in MINERALS for e in EVENTS for g in e[3]))

if __name__=="__main__": unittest.main()
