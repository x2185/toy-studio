import json
from pathlib import Path
import shutil
from uuid import uuid4
import unittest
from tools import products as m


class Products(unittest.TestCase):
    def setUp(self):
        tmp = Path(__file__).resolve().parent / ("fixture-" + uuid4().hex)
        tmp.mkdir()
        self.addCleanup(shutil.rmtree, tmp)
        self.p = tmp / "DEMO"
        m.initialize(self.p, "样车", True)
        self.src = self.p / m.META / "product.json"
        self.data = json.loads(self.src.read_text(encoding="utf8"))

    def save(self):
        self.src.write_text(m.dump(self.data), encoding="utf8")

    def test_duplicate(self):
        with self.assertRaises(FileExistsError):
            m.initialize(self.p, "other")
        self.assertEqual(m.validate(self.p)[0], self.data)

    def test_missing_claim(self):
        self.data["claims"][0]["evidence"] = []
        self.save()
        with self.assertRaises(ValueError):
            m.build(self.p)

    def test_invalid_paths(self):
        for rel in ("../file", "C:/Users", "/absolute", "x/../y"):
            with self.assertRaises(ValueError):
                m.safe(self.p, rel)

    def test_tamper(self):
        (self.p / m.FOLDERS[0] / "sample.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            m.build(self.p)

    def test_action_and_snapshot(self):
        self.data["required_actions"] = ["手推"]
        self.save()
        with self.assertRaises(ValueError):
            m.build(self.p, "script")
        rel = "01_原始素材/mock.mp4"
        (self.p / rel).write_bytes(b"mock")
        m.register(self.p, "A02", rel, "footage", "侧面,动作", "内部", "手推", "0-2s")
        with self.assertRaises(ValueError):
            m.register(self.p, "A02", rel, "footage", "重复", "内部")
        folder = Path(m.build(self.p, "script"))
        self.data["version"] = "1.1"
        self.save()
        other = Path(m.build(self.p, "script"))
        self.assertNotEqual(folder, other)
        self.assertEqual(json.loads((folder/"product.json").read_text(encoding="utf8"))["version"], "1.0")
        self.assertFalse((folder / rel).exists())
        self.assertNotIn("动力", (folder/"brief.md").read_text(encoding="utf8").split("## 素材")[0])
