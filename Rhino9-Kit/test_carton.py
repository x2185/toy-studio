import unittest
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).parent/"product-design-review"/"scripts"))
from carton import carton, verify
from design_route import plan


class Carton(unittest.TestCase):
    def setUp(self):
        self.job=dict(count=1,dimensions=[90.1,80,70],padding=5,gap=3)

    def test_rounding(self):
        data=carton(dict(self.job,round_to=5,wall=[3,4,5]))
        p=data["plans"][0]
        self.assertEqual(p["inner"],[105,90,80])
        self.assertEqual(p["outer"],[111,98,90])
        self.assertAlmostEqual(p["cbm"],.00097902)

    def test_unconfirmed(self):
        data=carton(self.job)
        self.assertIsNone(data["plans"][0]["outer"])
        self.assertEqual(data["cbm_basis"],"inner")

    def test_rotations(self):
        for n in (2,5,6,11):
            result=carton(dict(self.job,count=n,turn=True,side=True,flip=True,nest=True))
            for p in result["plans"]:
                self.assertEqual(len(p["moves"]),n)
                self.assertEqual(p["pairs"],n*(n-1)//2)
                self.assertAlmostEqual(p["each_cbm"]*n,p["cbm"])

    def test_overlap(self):
        with self.assertRaises(ValueError):
            verify([[[0,0,0,10,10,10]],[[8,0,0,18,10,10]]],[20]*3,[0]*3,0)

    def test_step_clearance(self):
        data=carton(dict(count=2,padding=0,gap=1,nest=True,turn=True,flip=True,
            parts=[[0,0,10,48,60,40],[0,0,0,100,60,10]]))
        self.assertEqual(data["plans"][0]["inner"],[100,60,51])

    def test_invalid(self):
        for arg in [dict(count=0),dict(wall=-1),dict(gap=-1),dict(round_to=0),
                    dict(dimensions=[10,float('nan'),20]),dict(max_outer=[1]*3,wall=3)]:
            with self.assertRaises(ValueError):
                carton(dict(self.job,**arg))

    def test_routing(self):
        self.assertEqual(plan("carton","step")["route"],"carton-step")
        self.assertEqual(plan("carton","live")["route"],"stop")
        self.assertFalse(plan("carton","dimensions",render=True)["render"])


if __name__=="__main__":
    unittest.main()
