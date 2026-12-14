"""Local ToyProjects manager. No network or skill installation."""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / "ToyProjects"
FIELDS = "id,path,kind,description,actions,timecode,rights,sha256".split(",")
KINDS = ("photo", "footage", "document", "concept", "render", "model")
FOLDERS = ["01_原始素材", "02_产品设计", "03_产品渲染", "04_营销策划",
           "05_视频生产", "06_反馈与复盘", "runs"]
META = "00_产品资料"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def safe(base, rel):
    need(isinstance(rel, str) and rel and not re.search(r'[:\\*?"<>|\x00-\x1f]', rel),
         f"路径无效 {rel}")
    path = base
    for part in rel.split("/"):
        need(part not in ("", ".", "..") and part == part.rstrip(". "), "路径无效")
        path = path / part
        need(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
             f"禁止链接 {path}")
    need(path.resolve().is_relative_to(base.resolve()), "路径越界")
    return path


def project(root, pid):
    need(re.fullmatch(r"[A-Z][A-Z0-9_-]{0,39}", pid), "编号应使用大写字母开头")
    need(not root.is_symlink() and root.resolve() == root.absolute(), "资料中心不能使用链接")
    need(not root.resolve().is_relative_to(REPO), "资料中心必须在源码仓库外")
    return safe(root, pid)


def new_data(pid, name):
    return dict(schema=1, product_id=pid, name=name, version="1.0", market="", audience="",
                language="", duration_seconds=None, product_url="", claims=[],
                required_actions=[], restrictions=[], creative_inputs=[], questions=[],
                cta="", disclosures=[])


def initialize(p, name, demo=False):
    need(name.strip(), "名称不能为空")
    data = new_data(p.name, name)
    rows = []
    if demo:
        example = REPO / "examples/demo-car"
        data.update(json.loads((example / "brief.json").read_text(encoding="utf8")))
    p.mkdir(parents=True, exist_ok=False)
    for folder in [META] + FOLDERS:
        (p / folder).mkdir()
    if demo:
        rel = FOLDERS[0] + "/sample.txt"
        shutil.copyfile(example / "sample.txt", p / rel)
        rows.append(["A01", rel, "document", "虚构样车说明", "", "", "仅供演示", digest(p / rel)])
    (p / META / "product.json").write_text(dump(data), encoding="utf8")
    with (p / META / "assets.csv").open("x", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([FIELDS] + rows)
    return build(p)


def nonempty(s):
    return isinstance(s, str) and bool(s.strip())


def validate(p):
    meta = safe(p, META)
    raw = safe(meta, "product.json").read_bytes()
    table = safe(meta, "assets.csv").read_bytes()
    return validate_content(p, raw, table)


def validate_content(p, raw, table):
    d = json.loads(raw.decode("utf-8-sig"))
    need(isinstance(d, dict) and d.keys() == new_data("", "").keys(), "产品字段缺失或多余")
    need(d["schema"] == 1 and d["product_id"] == p.name, "格式或产品编号错误")
    for key, value in new_data("", "").items():
        if isinstance(value, str):
            need(isinstance(d[key], str), key)
        if isinstance(value, list):
            need(isinstance(d[key], list), key)
            if key != "claims":
                need(all(map(nonempty, d[key])), key)
    need(nonempty(d["name"]) and nonempty(d["version"]), "缺名称或版本")
    sec = d["duration_seconds"]
    need(sec is None or (type(sec) is int and sec > 0), "时长无效")
    reader = csv.DictReader(io.StringIO(table.decode("utf-8-sig"), newline=""))
    need(reader.fieldnames == FIELDS, "素材表头无效")
    assets = {}
    for row in reader:
        aid = row["id"]
        need(None not in row and None not in row.values(), "素材列数错误")
        need(re.fullmatch(r"A[0-9]+", aid) and aid not in assets, f"重复或无效编号 {aid}")
        need(row["kind"] in KINDS and row["path"].split("/")[0] in FOLDERS[:-1], aid)
        file = safe(p, row["path"])
        need(file.is_file() and nonempty(row["description"]) and nonempty(row["rights"]),
             f"{aid} 缺文件、说明或使用限制")
        need(row["sha256"] == digest(file), f"{aid} 文件指纹不一致")
        assets[aid] = row
    for c in d["claims"]:
        need(isinstance(c, dict) and set(c) == {"text", "status", "evidence"}
             and nonempty(c["text"]) and c["status"] in ("confirmed", "inferred", "unknown")
             and isinstance(c["evidence"], list), "事实字段无效")
        need(all(nonempty(a) and a in assets for a in c["evidence"]), "证据编号不存在")
        if c["status"] == "confirmed":
            need(any(assets[a]["kind"] in ("photo", "footage", "document")
                     for a in c["evidence"]), "已确认事实缺少实物或资料证据")
    supported = {a.strip() for r in assets.values() if r["kind"] in ("photo", "footage")
                 for a in r["actions"].split("|")}
    missing = sorted(set(d["required_actions"]) - supported)
    return d, assets, missing, {"product.json": raw, "assets.csv": table}


def brief(d, assets, missing):
    lines = [f'# PRODUCT_BRIEF · {d["product_id"]} {d["name"]} · {d["version"]}']
    def section(title, items):
        lines.extend(["", "## " + title, ""] + (["- " + s for s in items] or ["- 暂无"]))
    def claims(ok):
        return [f'[{c["status"]}] {c["text"]} （{", ".join(c["evidence"]) or "无证据"}）'
                for c in d["claims"] if (c["status"] == "confirmed") == ok]
    section("已确认事实", claims(True))
    section("素材及使用限制", [
        f'{a} · {r["kind"]} · {r["description"]} · {r["path"]} · {r["timecode"]} · {r["rights"]}'
        for a, r in assets.items()])
    section("受众与定位", [f'{k} · {d[k]}' for k in
        ("market","audience","language","duration_seconds","product_url","cta") if d[k]])
    section("动作证据", [f'{a} · {r["actions"]}' for a,r in assets.items()
                        if r["actions"] and r["kind"] in ("photo","footage")])
    section("必须展示", d["required_actions"])
    section("限制与披露", d["restrictions"] + d["disclosures"])
    section("创意输入（需复核）", d["creative_inputs"])
    section("待确认，不用于卖点", claims(False) + d["questions"] +
            ["缺少实拍动作依据 · " + m for m in missing])
    return "\n".join(lines) + "\n"


def build(p, workflow=None, *, snapshot_only=False):
    d, assets, missing, files = validate(p)
    text = brief(d, assets, missing)
    target = safe(p, META + "/brief.md")
    if not snapshot_only:
        tmp = target.with_name("." + uuid4().hex)
        with tmp.open("x", encoding="utf8") as f:
            f.write(text)
        tmp.replace(target)
    if not workflow:
        return f"{target} | {len(assets)} assets | 缺少动作依据 {missing}"
    need(not missing, f"缺少动作依据 {missing}")
    need(nonempty(workflow), "任务名称为空")
    now = datetime.now(timezone.utc)
    rid = now.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    folder = safe(p, "runs/" + rid)
    folder.mkdir()
    files["brief.md"] = text.encode("utf8") if snapshot_only else target.read_bytes()
    for name, content in files.items():
        (folder / name).write_bytes(content)
    record = dict(run_id=rid, product_id=p.name, version=d["version"], workflow=workflow,
                  created=now.isoformat(), status="prepared", inputs=list(assets),
                  snapshot={n:digest(folder/n) for n in files}, skills_used=[],
                  selected_plan=None, outputs=[])
    (folder / "run.json").write_text(dump(record), encoding="utf8")
    return str(folder)


def register(p, aid, rel, kind, description, rights, actions="", timecode=""):
    _, assets, _, files = validate(p)
    need(re.fullmatch(r"A[0-9]+", aid) and aid not in assets, "重复或无效编号")
    need(kind in KINDS and rel.split("/")[0] in FOLDERS[:-1], "检查素材类型和目录")
    need(nonempty(description) and nonempty(rights), "必须填写说明和使用限制")
    need(not actions or kind in ("photo", "footage"), "只有实拍可登记动作")
    file = safe(p, rel)
    need(file.is_file(), "找不到素材")
    need(not any(file.samefile(safe(p, a["path"])) for a in assets.values()), "素材已登记")
    row = [aid, rel, kind, description, actions, timecode, rights, digest(file)]
    need(all(not v.lstrip().startswith(("=", "+", "-", "@")) for v in row), "不支持公式")
    table = safe(p, META + "/assets.csv")
    buf = io.StringIO(newline="")
    csv.writer(buf).writerow(row)
    before = files["assets.csv"]
    sep = b"" if before.endswith((b"\n", b"\r")) else b"\r\n"
    tmp = table.with_name("." + uuid4().hex)
    with tmp.open("xb") as f:
        f.write(before + sep + buf.getvalue().encode("utf8"))
    need(table.read_bytes() == before, "素材表已被修改，请重试")
    tmp.replace(table)
    return build(p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("list", "demo", "new", "build", "run", "hash", "add"):
        sub = commands.add_parser(cmd)
        if cmd not in ("list", "demo"):
            sub.add_argument("id")
        if cmd in ("new", "run", "hash"):
            sub.add_argument({"new":"name","run":"workflow","hash":"path"}[cmd])
        if cmd == "add":
            sub.add_argument("asset")
            sub.add_argument("path")
            sub.add_argument("kind", choices=KINDS)
            sub.add_argument("description")
            sub.add_argument("rights")
            sub.add_argument("--actions", default="")
            sub.add_argument("--timecode", default="")
    args = parser.parse_args()
    if args.cmd == "list":
        for child in sorted(ROOT.glob("*/")):
            if (child / META / "product.json").is_file():
                p = project(ROOT, child.name)
                data = json.loads(safe(p, META + "/product.json").read_text(encoding="utf-8-sig"))
                print(child.name, data["name"], data["version"])
        return
    p = project(ROOT, getattr(args, "id", "DEMO01"))
    if args.cmd == "demo":
        print(initialize(p, "虚构蓝色样车（仅演示）", True))
    elif args.cmd == "new":
        print(initialize(p, args.name))
    elif args.cmd == "hash":
        print(digest(safe(p, args.path)))
    elif args.cmd == "add":
        print(register(p, args.asset, args.path, args.kind, args.description,
                       args.rights, args.actions, args.timecode))
    else:
        print(build(p, getattr(args, "workflow", None)))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, csv.Error) as exc:
        raise SystemExit(f"ERROR: {exc}")
