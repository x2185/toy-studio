import sys
import unittest
import importlib.util
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parent/"product-design-review"/"scripts"))
import design_check
from carton import carton, round_up


class Precision(unittest.TestCase):
    def test_rounding_residue(self):
        for step in (1,5):
            for x in (100.,100.00000000000036,99.99999999999999):
                self.assertEqual(round_up(x,step),100.)
            self.assertEqual(round_up(100.000001,step),100.+step)
        self.assertEqual(round_up(.000001,5),5)

    def test_outer_limit(self):
        args=dict(count=1,dimensions=[100.00000000000036,50,30],padding=0,gap=0,
                  wall=5,round_to=5,max_outer=[110,60,40])
        self.assertEqual(carton(args)["plans"][0]["outer"],[110,60,40])
        args["dimensions"][0]=100.001
        with self.assertRaises(ValueError):
            carton(args)

    @unittest.skipIf(sys.version_info<(3,11),"tomllib")
    def test_config(self):
        from unittest.mock import MagicMock
        import io
        config=MagicMock()
        for arg,expected in [("8","review-version"),("9","configured-not-live-verified")]:
            config.open.return_value=io.BytesIO(
                ('[mcp_servers.rhino]\ncommand="rhino-mcp-router"\nargs=["--default-version","'+arg+'"]').encode())
            with patch("shutil.which",return_value="router"):
                self.assertEqual(design_check.connection(config),expected)

    def test_missing_dependencies(self):
        with patch("importlib.import_module",side_effect=ImportError("missing")):
            self.assertFalse(design_check.step_check()["ready"])


@unittest.skipUnless(all(importlib.util.find_spec(i) for i in ("numpy","scipy","OCP")),
                     "requires STEP dependencies")
class SolidTests(unittest.TestCase):
    def setUp(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        self.box=lambda *args:BRepPrimAPI_MakeBox(*args).Shape()

    def test_containment_and_touching(self):
        from step_pack import solid_distance,pose,I
        a,b=self.box(100,50,30),self.box(5,5,5)
        for x in (1,98,100):
            self.assertAlmostEqual(solid_distance(a,b.Moved(pose(I,[x,1,1]))),0.)
        self.assertAlmostEqual(solid_distance(a,b.Moved(pose(I,[103,1,1]))),3.)

    def test_deep_nesting(self):
        from step_pack import prepare,layout,I,pose
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
        shell=BRepPrimAPI_MakeCone(30,60,50).Shape()
        cavity=BRepPrimAPI_MakeCone(29,59,50).Shape().Moved(pose(I,(0,0,4)))
        cup=prepare(BRepAlgoAPI_Cut(shell,cavity).Shape(),"cup")
        _,result=layout([cup]*3,dict(padding=5,gap=1,nest=True))
        self.assertLess(result["cbm"],result["grid_cbm"])
        self.assertEqual(result["pairs"],3)
        self.assertGreaterEqual(result["minimum_clearance"],1)

    def test_mixed(self):
        from step_pack import prepare,layout
        a=prepare(self.box(40,40,20),"a")
        b=prepare(self.box(25,25,15),"b")
        _,result=layout([a,b],dict(padding=2,gap=2,wall=2,nest=True,turn=True,flip=True,stagger=True))
        self.assertEqual(result["solids"],2)
        self.assertAlmostEqual(result["minimum_clearance"],2)
        # Side-by-side uses less volume than the 48 x 48 x 45 stack.
        self.assertEqual(sorted(result["outer"]),[28,48,75])
        _,limited=layout([a,b],dict(padding=2,gap=2,wall=2,max_outer=[48,48,45]))
        self.assertEqual(limited["outer"],[48,48,45])

    def test_obstructed_path(self):
        # A body fits inside the cavity but cannot pass through its roof.
        from step_pack import prepare,approach,pose,I
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
        shell=BRepAlgoAPI_Cut(self.box(50,50,50),
              self.box(40,40,40).Moved(pose(I,[5,5,5]))).Shape()
        z=approach(prepare(shell,"a"),prepare(self.box(10,10,10),"b"),[20,20],1)
        self.assertAlmostEqual(z,51)


if __name__=="__main__":
    unittest.main()
