"""Project-local workflow runner. Codex performs each creative step."""
import argparse
import json
import re
from pathlib import Path
from uuid import uuid4
from . import products as m

BASE = m.REPO
EXTERNAL = Path.home() / ".codex/skills"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


CONFIG = read(BASE / "workflows/routes.json")
ROUTES = CONFIG["routes"]
STEPS = CONFIG["steps"]
LOCAL = read(BASE / "catalog/skills.json")["skills"]
DEPS = read(BASE / "catalog/dependencies.json")


def resolve(step):
    name, goal = STEPS[step]
    m.need(name in LOCAL or name in DEPS, "技能未登记")
    location = (BASE / "skills" if name in LOCAL else EXTERNAL) / name / "SKILL.md"
    if not location.is_file():
        return {"skill": name, "blocked": "未找到技能入口"}
    sha = m.digest(location)
    if name in LOCAL:
        m.need(sha == LOCAL[name]["sha256"]["SKILL.md"], "策划源码与登记版本不符")
    return dict(skill=name, instruction=str(location), goal=goal, sha256=sha,
                changed=name in DEPS and DEPS[name]["entry_sha256"] != sha)


def plan(p, route, source=None):
    data, assets, missing, _ = m.validate(p)
    m.need(route in ROUTES, "未知流程")
    m.need(not missing, f"缺动作证据 {missing}")
    m.need(route == "jimeng" or source is None, "只有即梦制作接受定稿编号")
    if route == "jimeng":
        m.need(source in assets and assets[source]["kind"] == "document",
               "请指定登记为 document 的定稿脚本编号 --source")
    kinds = {r["kind"] for r in assets.values()}
    if route in ("design", "render"):
        m.need(kinds & {"photo", "model", "render", "concept"}, "缺少设计参考图或模型")
    if route == "footage":
        m.need("footage" in kinds, "缺实拍原片")
    steps = list(ROUTES[route])
    if "actions" in steps and not data["required_actions"] and not any(r["actions"] for r in assets.values()):
        steps.remove("actions")
    return steps


def write(folder, record):
    temp = folder / (".state-" + uuid4().hex)
    with temp.open("x", encoding="utf8") as f:
        f.write(m.dump(record))
    temp.replace(folder / "run.json")


def start(p, route, request, source=None):
    m.need(m.nonempty(request), "请记录原始需求")
    steps = plan(p, route, source)
    folder = Path(m.build(p, route, snapshot_only=True))
    record = read(folder / "run.json")
    record.update(manager=1, request=request, selected_plan=source, steps=steps,
                  status="in_progress", history=[])
    write(folder, record)
    return folder


def inspect(p, rid):
    m.need(re.fullmatch(r"\d{8}T\d{6}Z-[a-f0-9]{8}", rid), "任务编号无效")
    folder = m.safe(p, "runs/" + rid)
    r = read(m.safe(folder, "run.json"))
    m.need(r.get("manager") == 1 and r["product_id"] == p.name and r["run_id"] == rid,
           "不是当前产品的调度任务")
    m.need(set(r["snapshot"]) == {"product.json","assets.csv","brief.md"}, "资料快照不完整")
    for name, sha in r["snapshot"].items():
        m.need(m.digest(m.safe(folder, name)) == sha, "资料快照已变化")
    for item in r["history"]:
        for name, sha in item["files"].items():
            m.need(m.digest(m.safe(folder, name)) == sha, "已有交付物发生变化")
    index = len(r["history"])
    m.need([x["step"] for x in r["history"]] == r["steps"][:index], "历史步骤不匹配")
    info = dict(folder=str(folder), request=r["request"], workflow=r["workflow"],
                selected_plan=r["selected_plan"], outputs=r["outputs"], status=r["status"])
    if index < len(r["steps"]):
        m.need(r["steps"] == plan(p, r["workflow"], r["selected_plan"]), "流程变化，请重新建档")
        for name in ("product.json", "assets.csv"):
            m.need(m.digest(m.safe(p, m.META + "/" + name)) == r["snapshot"][name],
                   "产品资料变化，请新建任务")
        step = r["steps"][index]
        info.update(step=step, deliverable=f"{index+1:02}-{step}.md", **resolve(step))
        if step in ("review", "render"):
            info["optional_guide"] = "DESIGN.md"
            info["optional_tools"] = (["tools.forms", "tools.cad_batch"] if step == "review"
                                      else ["tools/render_safe.ps1"])
        if step == "render":
            assets = m.validate(p)[1]
            if not any(a["kind"] == "model" and a["path"].lower().endswith(".bip")
                       for a in assets.values()):
                info["blocked"] = "缺登记为 model 的 .bip 场景，设计评审已保留"
    return folder, r, info


def advance(p, rid, step, extras=()):
    folder, r, info = inspect(p, rid)
    m.need(info.get("step") == step, "任务已结束或步骤不匹配")
    m.need("blocked" not in info, info.get("blocked"))
    files = {}
    for name in [info["deliverable"], *extras]:
        path = m.safe(folder, name)
        m.need(path.is_file() and path.stat().st_size and name not in r["outputs"]
               and name not in r["snapshot"] and name != "run.json", "交付物为空或重复")
        if name == info["deliverable"]:
            m.need(path.read_text(encoding="utf-8-sig").strip(), "空白交付物")
        files[name] = m.digest(path)
    if step in ("render", "cut"):
        extensions = (".png",".jpg",".jpeg",".webp",".exr",".tif",".tiff") if step == "render" else (
            ".mp4",".mov",".mkv",".avi","draft_content.json","draft_info.json")
        m.need(any(f.lower().endswith(extensions) for f in extras), "还需登记实际输出文件")
    name = info["skill"]
    r["history"].append(dict(step=step, files=files))
    r["outputs"].extend(files)
    r["skills_used"].append(dict(name=name, entry_sha256=info["sha256"],
                                 version=LOCAL.get(name, {}).get("version")))
    if len(r["history"]) == len(r["steps"]):
        r["status"] = "completed"
    write(folder, r)
    return inspect(p, rid)[2]


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="op", required=True)
    for op in ("preview", "start", "status", "done"):
        sub = subs.add_parser(op)
        sub.add_argument("product")
        if op in ("preview","start"):
            sub.add_argument("route", choices=ROUTES)
            sub.add_argument("--source")
            if op == "start":
                sub.add_argument("--request", required=True)
        else:
            sub.add_argument("run")
            if op == "done":
                sub.add_argument("step", choices=STEPS)
                sub.add_argument("files", nargs="*")
    a = parser.parse_args()
    p = m.project(m.ROOT, a.product)
    if a.op == "preview":
        result = [{s:resolve(s)} for s in plan(p,a.route,a.source)]
    elif a.op == "start":
        result = inspect(p, start(p,a.route,a.request,a.source).name)[2]
    elif a.op == "status":
        result = inspect(p,a.run)[2]
    else:
        result = advance(p,a.run,a.step,a.files)
    print(m.dump(result))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, m.csv.Error) as exc:
        raise SystemExit(f"ERROR: {exc}")
