import json
import shutil
from contextlib import contextmanager
from uuid import uuid4
from unittest.mock import patch
import unittest
from pathlib import Path
from xml.etree import ElementTree
from tools import forms, cad_batch


@contextmanager
def workspace(**kwargs):
    path = Path(__file__).parent / uuid4().hex
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


class Studies(unittest.TestCase):
    def test_directions(self):
        with workspace() as tmp:
            folder = Path(tmp) / "design"
            with self.assertRaises(ValueError):
                forms.build(folder, [0, 10, 30])
            forms.build(folder, [180, 80, 55])
            svg = ElementTree.parse(folder/"forms.svg")
            polygons = svg.findall(".//{*}polygon")
            self.assertEqual(len(set(p.get("points") for p in polygons)), 12)
            profiles = json.loads((folder/"sections.json").read_text())
            self.assertEqual(len(profiles), 6)
            for rows in profiles:
                self.assertEqual([max(axis) for axis in zip(*rows)], [180,40,27.5])
            with self.assertRaises(FileExistsError):
                forms.build(folder, [180, 80, 55])

    @patch("tools.cad_batch.tempfile.TemporaryDirectory", workspace)
    def test_recovery(self):
        with workspace() as tmp:
            root = Path(tmp)
            exe, gh, base = [root/name for name in ("Rhino.exe","a.gh","a.3dm")]
            for p in (exe, gh, base):
                p.write_bytes(b"source")
            calls = []

            def runner(app, folder, timeout):
                calls.append(json.loads((folder/"input.json").read_text())["values"])
                if len(calls) == 1:
                    raise TimeoutError()
                for f in cad_batch.FILES:
                    (folder/f).write_text('{"parts":1}')

            def batch():
                return cad_batch.run(exe, gh, base, root/"out", [[1],[2]], runner=runner)

            self.assertEqual(batch(), 1)
            self.assertEqual(batch(), 0)
            self.assertEqual(calls, [[1],[2],[1]])
            model = next((root/"out").glob("*/model.3dm"))
            model.write_bytes(b"manual change")
            self.assertEqual(batch(), 1)
            self.assertEqual(model.read_bytes(), b"manual change")
            self.assertEqual(len(calls), 3)
            base.write_bytes(b"new")
            self.assertEqual(batch(), 0)
            self.assertEqual(len(calls), 5)
