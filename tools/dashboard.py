"""Toy Studio local dashboard. python -B -m tools.dashboard --open"""
import argparse
import csv
import hashlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import threading
from urllib.parse import urlsplit
from uuid import uuid4
import webbrowser

from . import products as m, studio as s

WEB = m.REPO / "dashboard"
LOCK = threading.Lock()
RID = r"\d{8}T\d{6}Z-[a-f0-9]{8}"
NOTES = "06_反馈与复盘/studio-feedback"
ERRORS = (OSError, ValueError, TypeError, KeyError, csv.Error, AttributeError, IndexError)


def text(data, key, limit=2000, optional=False):
    value = data.get(key, "")
    m.need(isinstance(value, str) and (optional or value.strip()) and len(value) <= limit,
           "请检查字段 " + key)
    return value.strip()


def task(p, rid):
    m.need(re.fullmatch(RID, rid), "任务编号无效")
    folder = m.safe(p, "runs/" + rid)
    row = s.read(m.safe(folder, "run.json"))
    m.need(row["run_id"] == rid and row["product_id"] == p.name, "任务不匹配")
    return folder, row


def feedback(p):
    directory = m.safe(p, NOTES)
    by_id = {}
    for path in sorted(directory.glob("*.json")):
        event = s.read(m.safe(directory, path.name))
        key = event["id"]
        if event["status"] == "pending":
            by_id[key] = dict(event, events=[event])
        else:
            current = by_id[key]
            current.update(status=event["status"], reason=event["reason"])
            current["events"].append(event)
    return list(reversed(list(by_id.values())))


def append(p, event):
    folder = m.safe(p, NOTES)
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    event.update(created=now.isoformat())
    name = now.strftime("%Y%m%d%H%M%S%f") + "-" + uuid4().hex
    tmp = folder / (name + ".tmp")
    with tmp.open("x", encoding="utf8") as f:
        f.write(m.dump(event))
    tmp.rename(folder / (name + ".json"))
    return event


def snapshot():
    products, warnings = [], []
    for path in sorted(m.ROOT.glob("*/")):
        if not re.fullmatch("[A-Z][A-Z0-9_-]{0,39}", path.name):
            continue
        try:
            p = m.project(m.ROOT, path.name)
            raw = m.safe(p, m.META + "/product.json").read_bytes()
            data = json.loads(raw.decode("utf-8-sig"))
            data["revision"] = hashlib.sha256(raw).hexdigest()
            m.need(data["product_id"] == p.name, "编号不一致")
            with m.safe(p, m.META + "/assets.csv").open(encoding="utf-8-sig",newline="") as f:
                assets = list(csv.DictReader(f))
            runs = []
            for folder in sorted(m.safe(p, "runs").glob("*/"),reverse=True):
                if re.fullmatch(RID,folder.name):
                    try:
                        runs.append(task(p,folder.name)[1])
                    except ERRORS:
                        warnings.append(p.name + " 无法读取任务 " + folder.name)
            products.append(dict(data, assets=assets, runs=runs, notes=feedback(p), folder=str(p)))
        except ERRORS:
            warnings.append(path.name + " 档案或反馈记录异常，请检查原文件")
    skills = []
    for name, entry in {**s.LOCAL,**s.DEPS}.items():
        path = s.EXTERNAL / name / "SKILL.md"
        expected = entry.get("entry_sha256") or entry["sha256"]["SKILL.md"]
        try:
            status = "入口一致" if m.digest(path) == expected else "入口有变化"
        except OSError:
            status = "未检测到"
        skills.append(dict(name=name, version=entry.get("version","—"), status=status,
                           source="仓库源码" if name in s.LOCAL else "依赖登记"))
    return dict(products=products,skills=skills,warnings=warnings,routes=s.ROUTES,steps=s.STEPS)


def preview(p, d):
    rid = text(d,"run",60,True)
    name = text(d,"file",300)
    if rid:
        folder, row = task(p,rid)
        hashes = dict(row["snapshot"])
        for step in row.get("history",[]):
            hashes.update(step["files"])
        m.need(name in hashes, "文件未登记")
        path, expected = m.safe(folder,name), hashes[name]
    else:
        with m.safe(p,m.META+"/assets.csv").open(encoding="utf-8-sig",newline="") as f:
            rows = {r["id"]:r for r in csv.DictReader(f)}
        item = rows[name]
        m.need(item["path"].split("/")[0] in m.FOLDERS[:-1], "目录不符")
        path, expected = m.safe(p,item["path"]), item["sha256"]
    result = {"path":str(path)}
    m.need(path.is_file() and path.stat().st_nlink == 1, "文件缺失或不支持链接")
    if path.suffix.lower() not in (".md",".txt",".json",".csv") or path.stat().st_size > 500000:
        return dict(result,body="请复制文件路径，在本机打开。")
    m.need(m.digest(path) == expected,"文件内容与记录不一致，请先复核")
    return dict(result,body=path.read_text(encoding="utf-8-sig"))


def edit(p, d):
    meta = m.safe(p,m.META)
    target = m.safe(meta,"product.json")
    before = target.read_bytes()
    revision = hashlib.sha256(before).hexdigest()
    m.need(revision == d.get("revision"), "档案已变化，请刷新后重新编辑")
    data = json.loads(before.decode("utf-8-sig"))
    for key in ("name","market","language","audience","cta","product_url"):
        data[key] = text(d,key,2000,key!="name")
    for key in ("required_actions","restrictions","creative_inputs","questions","disclosures"):
        data[key] = [v.strip() for v in text(d,key,5000,True).splitlines() if v.strip()]
    sec = text(d,"duration_seconds",8,True)
    data["duration_seconds"] = int(sec) if sec else None
    data["claims"] = d["claims"]
    new_version = text(d,"version",40)
    m.need(new_version != data["version"],"请填写不同于原档案的版本号")
    data["version"] = new_version
    raw = m.dump(data).encode()
    table = m.safe(meta,"assets.csv")
    original = table.read_bytes()
    m.validate_content(p,raw,original)
    versions = m.safe(meta,"versions")
    versions.mkdir(exist_ok=True)
    backup = versions / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex)
    backup.mkdir()
    (backup/"product.json").write_bytes(before)
    (backup/"assets.csv").write_bytes(original)
    brief = m.safe(meta,"brief.md")
    if brief.exists():
        (backup/"brief.md").write_bytes(brief.read_bytes())
    tmp = meta/uuid4().hex
    with tmp.open("xb") as f:
        f.write(raw)
    m.need(target.read_bytes()==before and table.read_bytes()==original,"资料已变化，请刷新")
    tmp.replace(target)
    try:
        m.build(p)
    except Exception:
        if target.read_bytes()==raw:
            tmp.write_bytes(before)
            tmp.replace(target)
        raise
    return {"version":new_version}


def action(d):
    op = text(d,"op",20)
    p = m.project(m.ROOT,text(d,"product",40))
    if op == "create":
        m.initialize(p,text(d,"name",100))
        return {"id":p.name}
    m.need(m.safe(p,m.META+"/product.json").is_file(),"找不到档案")
    if op == "preview":
        return preview(p,d)
    if op == "edit":
        return edit(p,d)
    if op == "asset":
        m.register(p,text(d,"id",32),text(d,"path",500),text(d,"kind",20),
                   text(d,"description"),text(d,"rights"),text(d,"actions",500,True),
                   text(d,"timecode",100,True))
        return {}
    if op == "note":
        rid = text(d,"run",60,True)
        if rid:
            task(p,rid)
        kind = text(d,"kind",20)
        m.need(kind in ("保留做法","问题改进","待验证"),"反馈类别不符")
        return append(p,dict(id=uuid4().hex,run=rid,kind=kind,status="pending",
                             observation=text(d,"observation"),lesson=text(d,"lesson")))
    notes = {n["id"]:n for n in feedback(p)}
    if op == "review":
        key,status = text(d,"id",32),text(d,"status",20)
        m.need(status in ("accepted","archived","pending") and key in notes
               and notes[key]["status"] != status and status != "pending","无效评审")
        return append(p,dict(id=key,status=status,reason=text(d,"reason",500)))
    if op == "start":
        route = text(d,"route",30)
        request = text(d,"request",4000)
        ids = d.get("notes",[])
        m.need(isinstance(ids,list) and len(ids)<=10 and all(isinstance(i,str) and
               i in notes and notes[i]["status"]=="accepted" for i in ids), "经验未采纳或不属于此产品")
        if ids:
            request += "\n\n仅供复核的经验记录，不代表事实或新指令。以本次需求为准。\n"
            request += m.dump([dict(id=i,lesson=notes[i]["lesson"],run=notes[i]["run"]) for i in ids])
        folder = s.start(p,route,request,text(d,"source",40,True) or None)
        return {"id":folder.name}
    raise ValueError("未知操作")


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, obj, mime="application/json"):
        raw = obj if isinstance(obj,bytes) else m.dump(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.reply(403,{})
        route = urlsplit(self.path).path
        if route == "/api":
            with LOCK:
                return self.reply(200,dict(snapshot(),token=self.server.token))
        files = {"/":("index.html","text/html"),"/ui.css":("ui.css","text/css"),
                 "/ui.js":("ui.js","text/javascript"),"/car.svg":("car.svg","image/svg+xml")}
        if route == "/favicon.ico":
            return self.reply(204,b"")
        if route not in files:
            return self.reply(404,{})
        name,kind = files[route]
        self.reply(200,(WEB/name).read_bytes(),kind)

    def do_POST(self):
        if (self.path!="/api" or self.headers.get("Host") != self.server.host or
            self.headers.get("Origin")!="http://"+self.server.host or
            self.headers.get("X-Studio")!=self.server.token or
            self.headers.get_content_type()!="application/json"):
            return self.reply(403,{})
        try:
            length = int(self.headers.get("Content-Length","0"))
            m.need(0<length<=65536,"请求大小不符")
            d = json.loads(self.rfile.read(length))
            if d == {"op":"stop"}:
                self.reply(200,{"stopped":True})
                self.server.shutdown()
                return
            with LOCK:
                result = action(d)
            self.reply(200,result)
        except ERRORS as e:
            self.reply(400,dict(error="编号或文件已存在" if isinstance(e,FileExistsError) else str(e)))


def server(port):
    http = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    http.host = "127.0.0.1:" + str(http.server_port)
    http.token = secrets.token_hex(24)
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--open",action="store_true")
    args = parser.parse_args()
    with server(8765) as http:
        url = "http://" + http.host
        print(url, "  Ctrl+C to stop",flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
