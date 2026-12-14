import shutil
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from tools import studio as s
from tools import products as m


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = Path(__file__).resolve().parent / ("route-" + uuid4().hex)
        tmp.mkdir()
        self.addCleanup(shutil.rmtree, tmp)
        self.p = tmp / "DEMO"
        m.initialize(self.p, "样车", True)
        self.ext = tmp / "external"
        mock = patch.object(s, "EXTERNAL", self.ext)
        mock.start()
        self.addCleanup(mock.stop)
        for name, _ in s.STEPS.values():
            if name not in s.LOCAL:
                (self.ext / name).mkdir(parents=True)
                (self.ext / name / "SKILL.md").write_text("offline stub")

    def asset(self, aid, name, kind, actions=""):
        rel = m.FOLDERS[0] + "/" + name
        (self.p / rel).write_bytes(b"mock")
        m.register(self.p, aid, rel, kind, "test", "internal", actions)

    def finish(self, folder, expected, files=()):
        info = s.inspect(self.p, folder.name)[2]
        self.assertEqual(info["step"], expected)
        (folder / info["deliverable"]).write_text("offline test")
        return s.advance(self.p, folder.name, expected, files)

    def test_plan_and_resume(self):
        brief = self.p / m.META / "brief.md"
        brief.write_bytes(b"original")
        self.assertEqual(s.plan(self.p,"script"), ["brief","styles","script"])
        self.assertFalse(list((self.p / "runs").iterdir()))
        folder = s.start(self.p, "planning", "offline")
        with self.assertRaises(ValueError):
            s.advance(self.p, folder.name, "script")
        with self.assertRaisesRegex(ValueError, "交付物"):
            s.advance(self.p, folder.name, "brief")
        for step in ("brief","styles","script","prompts"):
            info = self.finish(folder, step)
        self.assertEqual(info["status"], "completed")
        self.assertEqual(brief.read_bytes(), b"original")
        with self.assertRaises(ValueError):
            s.advance(self.p, folder.name, "prompts")
        (folder / info["outputs"][0]).write_bytes(b"modified")
        with self.assertRaises(ValueError):
            s.inspect(self.p, folder.name)

    def test_design_without_scene(self):
        self.asset("A02","a.jpg","photo")
        self.assertEqual(s.plan(self.p,"design"), ["brief","review"])
        folder = s.start(self.p,"render","preview")
        self.finish(folder,"brief")
        self.assertIn("blocked",self.finish(folder,"review"))
        self.assertEqual(len(s.read(folder/"run.json")["outputs"]),2)

    def test_jimeng(self):
        with self.assertRaises(ValueError):
            s.plan(self.p,"jimeng")
        self.asset("A02","ref.jpg","photo","手推")
        self.assertEqual(s.plan(self.p,"jimeng","A01"),["brief","actions","prompts","package"])
        with self.assertRaises(ValueError):
            s.plan(self.p,"jimeng","A02")

    def test_real_file_required(self):
        with self.assertRaises(ValueError):
            s.plan(self.p,"footage")
        self.asset("A02","raw.mp4","footage")
        folder = s.start(self.p,"footage","cut")
        self.finish(folder,"brief")
        with self.assertRaises(ValueError):
            self.finish(folder,"cut")
        (folder/"result.mp4").write_bytes(b"fixture")
        self.assertEqual(self.finish(folder,"cut",["result.mp4"])["status"],"completed")

    def test_changed_input(self):
        folder = s.start(self.p,"script","test")
        self.asset("A02","raw.mp4","footage")
        with self.assertRaises(ValueError):
            s.inspect(self.p,folder.name)

    def test_missing_external(self):
        self.asset("A02","ref.jpg","photo")
        folder = s.start(self.p,"design","test")
        with patch.object(s,"EXTERNAL",self.ext/"missing"):
            self.assertIn("blocked",self.finish(folder,"brief"))
