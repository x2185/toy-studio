import copy
import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from tools import team as t


class TeamTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parent / ("team-" + uuid4().hex)
        root.mkdir()
        self.addCleanup(shutil.rmtree, root)
        self.team = t.Team(root/"skills")
        self.old = t.catalog(lambda n:(t.BASE/n).read_bytes())
        self.name = "product-brief-builder"
        self.path = self.team.root/self.name/"SKILL.md"
        self.new = copy.deepcopy(self.old)
        for item in self.new.values():
            item["version"] = "0.2.0"
            data = t.unpack(item,"SKILL.md") + b"\nnew release"
            item["data"]["SKILL.md"] = t.base64.b64encode(data).decode()
            item["sha256"]["SKILL.md"] = t.sha(data)
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)

    def run_op(self, action, target=None, profile="planning"):
        self.team.execute(action,target or self.old,profile,True)

    def test_preview_and_cancel(self):
        self.team.execute("install", self.old)
        with patch("builtins.input",return_value="N"):
            self.team.execute("install", self.old,apply="ask")
        self.assertFalse(self.team.root.exists())
        self.assertFalse(self.team.store.exists())

    def test_profiles(self):
        for name in t.PROFILES:
            self.run_op("install",profile=name)
            self.assertEqual(set(self.team.load()["current"]),set(t.PROFILES[name]))
            self.run_op("rollback")
            self.assertFalse(list(self.team.root.iterdir()))

    def test_upgrade_rollback_personal_files(self):
        self.run_op("install")
        memory = self.path.parent / "memory.txt"
        memory.write_bytes(b"private")
        before = self.path.read_bytes()
        self.run_op("install")
        self.run_op("update",self.new)
        self.assertNotEqual(before,self.path.read_bytes())
        self.run_op("update",self.old)
        self.assertEqual(len(self.team.load()["history"]),2)
        self.run_op("rollback")
        self.assertEqual(before,self.path.read_bytes())
        self.run_op("rollback")
        self.assertFalse(self.path.exists())
        self.assertEqual(memory.read_bytes(), b"private")
        self.assertNotIn(b"private", self.team.db.read_bytes())

    def test_no_takeover(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(t.unpack(self.old[self.name],"SKILL.md"))
        self.run_op("install")
        self.assertNotIn(self.name,self.team.load()["current"])
        self.run_op("update",self.new)
        self.run_op("rollback")
        self.run_op("rollback")
        self.assertTrue(self.path.exists())

    def test_user_edit(self):
        self.run_op("install")
        self.path.write_bytes(b"personal")
        for op in ("update","rollback"):
            with self.assertRaises(ValueError):
                self.run_op(op,self.new)
        self.assertEqual(self.path.read_bytes(),b"personal")
        self.assertEqual(len(self.team.load()["history"]),1)

    def test_bad_release(self):
        with self.assertRaises(ValueError):
            t.catalog(lambda n:b"bad" if n.endswith(".md") else (t.BASE/n).read_bytes())
        self.run_op("install")
        self.new[self.name]["version"]="0.1.0"
        with self.assertRaises(ValueError):
            self.run_op("update",self.new)

    def test_failure_reverts_batch(self):
        self.run_op("install")
        original = t.atomic
        def write(path,data):
            if path == self.path:
                raise OSError("mock error")
            original(path,data)
        with patch.object(t,"atomic",write), self.assertRaises(OSError):
            self.run_op("update",self.new)
        self.assertFalse(self.team.pending.exists())
        for n,item in self.old.items():
            self.assertTrue(self.team.matches(n,item))

    def test_recover(self):
        self.run_op("install")
        self.team.pending.write_text(json.dumps({"old":self.old,"new":self.new}))
        self.path.write_bytes(t.unpack(self.new[self.name],"SKILL.md"))
        with self.assertRaises(ValueError):
            self.run_op("update",self.new)
        self.run_op("recover")
        self.assertEqual(self.path.read_bytes(),t.unpack(self.old[self.name],"SKILL.md"))

    def test_corrupt_history(self):
        self.run_op("install")
        self.run_op("update",self.new)
        state = self.team.load()
        state["history"][-1]["before"][self.name]["data"]["SKILL.md"]="AAAA"
        self.team.db.write_text(json.dumps(state))
        with self.assertRaises(ValueError):
            self.run_op("rollback")
        self.assertTrue(self.team.matches(self.name,self.new[self.name]))

    def test_parallel_install(self):
        self.team.store.mkdir()
        with t.exclusive(self.team.lock), self.assertRaises(OSError):
            self.run_op("install")
        self.assertFalse(self.path.exists())
        self.run_op("install")
        self.assertTrue(self.path.exists())
