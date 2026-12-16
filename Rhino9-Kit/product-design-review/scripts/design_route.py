"""Deterministic routing for design-review. No CAD writes or renderer launches."""
import json
import sys


def plan(task, source, caps=(), snapshot=None, render=False):
    if task not in ("inspect", "color", "simple", "surface", "variants", "batch", "measure", "render","carton"):
        raise ValueError("unknown task")
    if source not in ("live", "rhino7", "mesh", "sculta", "bip", "photo","step","dimensions"):
        raise ValueError("unknown source")
    if type(render) is not bool or not isinstance(caps, (list, tuple)):
        raise ValueError("invalid flags")
    def stop(reason):
        return {"route": "stop", "reason": reason, "render": False}

    def ready(name, **extra):
        return dict(route=name, render=render and name == "keyshot",
                    needs_scene=render and task not in ("inspect","measure") and name != "keyshot", **extra)

    if task == "carton":
        if source in ("step","dimensions","rhino7"):
            return dict(route="carton-"+source,render=False)
        if source!="live":
            return stop("请提供 STEP、可读取的 Rhino 工程或真实尺寸")
        if not snapshot or "python" not in caps:
            return stop("请先连接当前犀牛并确认选区")
    elif source == "step" and task in ("surface", "simple", "variants", "measure"):
        return ready("step-review-copy")
    elif source in ("step","dimensions"):
        return stop("该输入路线仅用于箱规")
    if task == "render":
        if not render:
            return stop("尚未要求正式渲染")
        return ready("keyshot") if source == "bip" else stop("先确认匹配新几何的 BIP 场景")
    if source == "bip":
        return ready("keyshot") if task == "color" and render else ready("scene-review")
    if source == "photo":
        return ready("concept-only")
    if source in ("mesh", "sculta"):
        return ready("sculta") if task not in ("inspect", "measure") else ready("mesh-review")
    if source == "rhino7":
        if task in ("inspect", "measure"):
            return ready("rhino7-review")
        if task in ("variants", "batch") and "template" in caps:
            return ready("rhino7-gh-batch")
        return ready("offline-copy")
    if not snapshot:
        return stop("现场未连接或尚无回读，不能用磁盘文件替代")
    if snapshot.get("version") != 9 or not snapshot.get("serial") or not snapshot.get("pid"):
        return stop("未确认 Rhino 9 实例及文档")
    rows = snapshot.get("selection", [])
    if task == "inspect":
        return ready("inspect", count=len(rows))
    if not rows or snapshot.get("count") != len(rows):
        return stop("请在目标工程中选中要处理的零件")
    if task == "measure":
        return ready("live-measure")
    if not snapshot.get("token") or snapshot.get("units") in (None, "", "None", "Unset") or not snapshot.get("tolerance", 0) > 0:
        return stop("缺少选区指纹或有效的单位、公差")
    if any(not r.get("editable") or not r.get("id") for r in rows):
        return stop("请先选取可编辑的独立整件，子面、块、引用和锁定件不自动扩选")
    if "python" not in caps:
        return stop("当前连接不能执行受保护的副本操作，仅提供建议")
    if task=="carton":
        return dict(route="carton-live",token=snapshot["token"],render=False)
    route = "rhino-python"
    if task in ("variants", "batch") and "grasshopper" in caps and "template" in caps:
        route = "gh-template"
    elif task == "batch" and "script" in caps:
        route = "fixed-script"
    elif task == "simple" and "commands" in caps:
        route = "native-on-copy"
    elif task == "color":
        route = "color-copy"
    return ready(route, token=snapshot["token"], verify="reread-before-write")


if __name__ == "__main__":
    print(json.dumps(plan(**json.load(sys.stdin)), ensure_ascii=False))
