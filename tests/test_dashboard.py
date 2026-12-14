import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from uuid import uuid4
from threading import Thread
from http.client import HTTPConnection
from tools import dashboard as d


class WebTests(unittest.TestCase):
    def setUp(self):
        self.root = d.m.ROOT.parent / ("test-web-" + uuid4().hex)
        self.root.mkdir()
        self.addCleanup(shutil.rmtree,self.root)
        mock = patch.object(d.m,"ROOT",self.root)
        mock.start()
        self.addCleanup(mock.stop)
        self.p = self.root/"DEMO"
        d.m.initialize(self.p,"样车",True)
        self.note = dict(op="note",product="DEMO",kind="问题改进",lesson="补实拍",observation="缺素材")
        self.start = dict(op="start",product="DEMO",route="script",request="分镜")

    def test_feedback_is_opt_in(self):
        key = d.action(self.note)["id"]
        with self.assertRaises(ValueError):
            d.action(dict(self.start,notes=[key]))
        review = dict(op="review",product="DEMO",id=key,status="accepted",reason="已复核")
        d.action(review)
        rid = d.action(self.start)["id"]
        self.assertNotIn("补实拍",d.task(self.p,rid)[1]["request"])
        used = d.action(dict(self.start,notes=[key]))["id"]
        self.assertIn("补实拍",d.task(self.p,used)[1]["request"])
        d.action(dict(review,status="archived"))
        with self.assertRaises(ValueError):
            d.action(dict(self.start,notes=[key]))
        self.assertEqual(len(d.feedback(self.p)[0]["events"]),3)
        self.assertIn("补实拍",d.task(self.p,used)[1]["request"])

    def test_isolation(self):
        key = d.action(self.note)["id"]
        d.action(dict(op="create",product="SECOND",name="另一个产品"))
        with self.assertRaises(ValueError):
            d.action(dict(self.start,notes=[key],product="SECOND"))
        with self.assertRaises(FileExistsError):
            d.action(dict(op="create",product="DEMO",name="覆盖"))
        with self.assertRaises(ValueError):
            d.action(dict(self.note,product="../DEMO"))

    def test_output(self):
        rid = d.action(self.start)["id"]
        item = dict(product="DEMO",op="preview",run=rid,file="brief.md")
        self.assertIn("DEMO",d.action(item)["body"])
        with self.assertRaises(ValueError):
            d.action(dict(item,file="../product.json"))
        (self.p/"runs"/rid/"brief.md").write_text("changed")
        with self.assertRaises(ValueError):
            d.action(item)

    def test_version_and_evidence(self):
        data=d.snapshot()["products"][0]
        target=self.p/d.m.META/"product.json"
        initial=target.read_bytes()
        edit=dict(op="edit",product="DEMO",revision=data["revision"],name="样车",
                  version="1.1",claims=data["claims"])
        with self.assertRaises(ValueError):
            d.action(dict(edit,claims=[dict(text="未证实",status="confirmed",evidence=[])]))
        self.assertEqual(target.read_bytes(),initial)
        d.action(edit)
        backup=next((target.parent/"versions").glob("*/product.json"))
        self.assertEqual(backup.read_bytes(),initial)
        self.assertEqual(json.loads(target.read_bytes())["version"],"1.1")
        with self.assertRaises(ValueError):
            d.action(edit)

    def test_http(self):
        with d.server(0) as server:
            t = Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                def send(headers):
                    conn = HTTPConnection(server.host,timeout=3)
                    conn.request("POST","/api",json.dumps(self.note),headers)
                    res = conn.getresponse()
                    res.read()
                    conn.close()
                    return res.status
                good = {"X-Studio":server.token,"Origin":"http://"+server.host,"Content-Type":"application/json"}
                for bad in [{"Host":"wrong"},{"Origin":"http://wrong"},{"X-Studio":"wrong"}]:
                    self.assertEqual(send(good|bad),403)
                self.assertEqual(send(good),200)
            finally:
                server.shutdown()
                t.join()
