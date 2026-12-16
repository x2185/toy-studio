import sys
import uuid
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "product-design-review/scripts"))
from design_route import plan


class ReviewTests(unittest.TestCase):
    def test_route(self):
        self.assertEqual(plan("surface", "step")["route"], "step-review-copy")
        self.assertEqual(plan("carton", "step")["route"], "carton-step")

    def test_copy_and_review(self):
        try:
            from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
            from step_review import export_copy, review
        except ModuleNotFoundError as exc:
            if exc.name in ("OCP", "scipy", "numpy"):
                self.skipTest(str(exc))
            raise
        step = Path(__file__).parent / (uuid.uuid4().hex + ".step")
        self.addCleanup(step.unlink, missing_ok=True)
        self.addCleanup(step.with_suffix(".html").unlink, missing_ok=True)
        html = step.with_suffix(".html")
        before = BRepPrimAPI_MakeBox(10, 20, 30).Solid()
        after = BRepPrimAPI_MakeBox(10, 20, 32).Solid()
        checked = export_copy([after], step)
        with self.assertRaises(FileExistsError):
            export_copy([before], step)
        review(html, "sample", [("body", before, checked[0], "height +2", [0,0,0])], "test")
        data = html.read_text(encoding="utf8")
        self.assertNotIn("__DATA__", data)
        self.assertIn("WebGLRenderer", data)
