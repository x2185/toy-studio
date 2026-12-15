import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent / "product-design-review" / "scripts"))
from design_route import plan
import rhino9_live


class Routes(unittest.TestCase):
    def setUp(self):
        self.live = dict(version=9, serial=2, pid=42, units="Millimeters", tolerance=.01,
                         count=1, selection=[dict(id="fixture", editable=True)], token="a")

    def test_live_routes(self):
        for task, caps, route in [
                ("color", [], "color-copy"), ("simple", ["commands"], "native-on-copy"),
                ("simple", [], "rhino-python"), ("surface", [], "rhino-python"),
                ("variants", ["grasshopper"], "rhino-python"),
                ("variants", ["grasshopper", "template"], "gh-template"),
                ("batch", ["script"], "fixed-script")]:
            with self.subTest(task=task, route=route):
                result = plan(task, "live", ["python"] + caps, self.live)
                self.assertEqual(result["route"], route)
                self.assertFalse(result["render"])

    def test_stop(self):
        for changes in [dict(version=7), dict(token=""), dict(pid=0), dict(units="Unset"),
                        dict(count=0, selection=[]), dict(tolerance=0),
                        dict(selection=[dict(id="fixture", editable=False)])]:
            result = plan("surface", "live", ["python"], dict(self.live, **changes), True)
            self.assertEqual(result["route"], "stop")
            self.assertFalse(result["render"])
        self.assertEqual(plan("simple", "live", snapshot=self.live)["route"], "stop")
        self.assertEqual(plan("variants", "live", ["template"])["route"], "stop")

    def test_inspect(self):
        result = plan("inspect", "live", snapshot=dict(self.live, count=0, selection=[]), render=True)
        self.assertEqual(result["route"], "inspect")
        self.assertFalse(result["render"])

    def test_render(self):
        self.assertFalse(plan("render","bip")["render"])
        self.assertTrue(plan("render","bip",render=True)["render"])
        self.assertFalse(plan("variants","live",["python"],self.live,True)["render"])
        with self.assertRaises(ValueError):
            plan("render","bip",render="false")

    def test_legacy(self):
        self.assertEqual(plan("measure","rhino7")["route"], "rhino7-review")
        self.assertEqual(plan("variants","rhino7",["template"])["route"], "rhino7-gh-batch")
        self.assertEqual(plan("surface","mesh")["route"], "sculta")
        self.assertEqual(plan("surface","photo")["route"], "concept-only")

    def test_drift(self):
        with patch.object(rhino9_live,"snapshot",return_value=self.live):
            self.assertEqual(rhino9_live.check_selection("a"), self.live)
            with self.assertRaises(ValueError):
                rhino9_live.check_selection("b")


if __name__ == "__main__":
    unittest.main()
