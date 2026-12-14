"""Optional UI test. Run from repo root with python -B -m tests.smoke_dashboard."""
import subprocess
import threading
import shutil
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from tools import dashboard as d


def smoke():
    test = d.m.ROOT.parent/("smoke-"+uuid4().hex)
    test.mkdir()
    try:
        with patch.object(d.m,"ROOT",test), d.server(0) as server:
            p=test/"DEMO01"
            d.m.initialize(p,"虚构蓝色样车（仅演示）",True)
            d.m.build(p,"planning")
            r=d.s.start(p,"script","仅测试")
            for step in ("brief","styles","script"):
                info=d.s.inspect(p,r.name)[2]
                (r/info["deliverable"]).write_text("demo")
                d.s.advance(p,r.name,step)
            t=threading.Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                subprocess.run(["node","tests/dashboard_ui.cjs","http://"+server.host,
                                str(Path.cwd()/"dashboard-preview.png")],check=True,timeout=60)
            finally:
                server.shutdown()
                t.join()
    finally:
        shutil.rmtree(test)


if __name__=="__main__":
    smoke()
