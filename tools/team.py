"""Offline-first Toy Studio installer. Only named, managed files are writable."""
import argparse
import base64
from contextlib import contextmanager
import hashlib
import io
import json
import os
import sys
from pathlib import Path
import re
import stat
import subprocess
from uuid import uuid4
import zipfile

BASE = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "agents/openai.yaml")
PROFILES = json.loads((BASE / "catalog/team.json").read_text(encoding="utf8"))
NAMES = set(PROFILES["planning"])
REMOTE = "repos/x2185/toy-studio"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def version(s):
    check(isinstance(s, str) and re.fullmatch(r"\d+\.\d+\.\d+", s), "版本号无效")
    return tuple(map(int, s.split(".")))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def online():
    def api(path):
        return subprocess.run(["gh","api",REMOTE + path], stdout=subprocess.PIPE,
                              check=True, timeout=90).stdout
    tags = json.loads(api("/tags?per_page=100"))
    stable = [t for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+", t["name"])]
    check(stable, "未找到稳定标签")
    tag = max(stable, key=lambda t:version(t["name"][1:]))
    commit = tag["commit"]["sha"]
    check(re.fullmatch("[0-9a-f]{40}", commit), "提交编号无效")
    print("GitHub", tag["name"], commit)
    archive = zipfile.ZipFile(io.BytesIO(api("/zipball/" + commit)))
    prefix = archive.namelist()[0].split("/")[0] + "/"
    def read(name):
        entry = archive.getinfo(prefix + name)
        check(entry.file_size < 2000000, "分发文件过大")
        return archive.read(entry)
    return read


def catalog(read):
    entries = json.loads(read("catalog/skills.json"))["skills"]
    check(NAMES and all(re.fullmatch(r"[a-z][a-z0-9-]{1,63}", n) for n in NAMES),
          "非法技能名")
    check(all(values and set(values) <= NAMES for values in PROFILES.values()), "组合错误")
    result = {}
    for name in sorted(NAMES):
        entry = entries[name]
        version(entry["version"])
        check(not entry["requires"] and set(entry["sha256"]) == set(FILES), "分发格式不支持")
        data = {rel:read("skills/" + name + "/" + rel) for rel in FILES}
        check({r:sha(b) for r,b in data.items()} == entry["sha256"], name + " 源码校验失败")
        check("name: " + name in data["SKILL.md"].decode("utf8").splitlines(), "技能名称不符")
        result[name] = {"version":entry["version"],"sha256":entry["sha256"],"data":{
            r:base64.b64encode(b).decode("ascii") for r,b in data.items()}}
    return result


def plain(path):
    for part in [path, *path.parents]:
        try:
            st = part.lstat()
        except FileNotFoundError:
            continue
        check(not stat.S_ISLNK(st.st_mode) and not getattr(st,"st_file_attributes",0) & 1024,
              "拒绝链接或重解析点 " + str(part))
    return path


def atomic(path, data):
    plain(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(".toy-" + uuid4().hex)
    try:
        with temp.open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def unpack(item, rel):
    if item is None:
        return None
    version(item["version"])
    check(set(item["data"]) == set(FILES), "备份格式不符")
    data = base64.b64decode(item["data"][rel], validate=True)
    check(sha(data) == item["sha256"][rel], "历史文件校验失败")
    return data


@contextmanager
def exclusive(path):
    # The OS releases the lock when the process exits, even after a crash.
    with plain(path).open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class Team:
    def __init__(self, root):
        self.root = plain(Path(root).absolute())
        check(self.root.name == "skills", "目标必须是 skills 目录")
        self.store = plain(self.root.parent / ".toy-studio-team")
        self.db = plain(self.store / "history.json")
        self.lock = plain(self.store / "busy")
        self.pending = plain(self.store / "pending.json")

    def load(self):
        if not self.db.exists():
            return {"current":{}, "history":[]}
        state = json.loads(self.db.read_bytes())
        check(set(state["current"]) <= NAMES, "管理清单出现未知技能")
        return state

    def path(self, name, rel):
        check(name in NAMES and rel in FILES, "未知路径")
        return plain(self.root / name / rel)

    def matches(self, name, item):
        return all(self.content(name,r) == unpack(item,r) for r in FILES)

    def content(self, name, rel):
        path = self.path(name,rel)
        if not path.exists():
            return None
        check(path.is_file() and path.stat().st_nlink == 1, "非普通文件 " + str(path))
        return path.read_bytes()

    def plan(self, state, action, packages, profile):
        old = state["current"]
        new = old.copy()
        history = state["history"][:]
        if action == "rollback":
            check(history, "没有可回滚的操作")
            item = history.pop()
            new = item["before"]
            check(set(new) <= NAMES, "备份含未知技能")
            print("撤销",item["id"],item["action"])
        else:
            selected = PROFILES[profile] if action == "install" else sorted(old)
            for name in selected:
                target = packages[name]
                folder = plain(self.root / name)
                if name in old:
                    check(self.matches(name,old[name]), name + " 有本地改动，取消整批操作")
                if name not in old:
                    if folder.exists():
                        print("保留已有，未接管",name)
                    else:
                        new[name] = target
                elif action == "install":
                    print("已受管，安装不升级",name)
                else:
                    previous = old[name]
                    v, w = version(previous["version"]), version(target["version"])
                    check(w != v or target == previous, name + " 同版内容不符")
                    if w > v:
                        new[name] = target
                    elif w < v:
                        print("跳过旧版",name)
            history.append({"id":uuid4().hex[:12],"action":action,"before":old})
        changed = [n for n in sorted(set(old)|set(new)) if old.get(n) != new.get(n)]
        for name in changed:
            for rel in FILES:
                unpack(new.get(name),rel)
            check(self.matches(name,old.get(name)), name + " 有本地改动，取消整批操作")
            print(name, old.get(name,{}).get("version","-"), "=>",
                  new.get(name,{}).get("version","-"))
        return {"current":new,"history":history},changed

    def restore(self, original, desired):
        # Also handles an interrupted batch where some files already match.
        for name in sorted(set(original)|set(desired)):
            if original.get(name) == desired.get(name):
                continue
            for rel in FILES:
                path = self.path(name,rel)
                before = unpack(original.get(name),rel)
                after = unpack(desired.get(name),rel)
                actual = self.content(name,rel)
                if actual == after:
                    continue
                check(actual == before, "文件在操作中发生变化 " + str(path))
                if after is None:
                    path.unlink()
                elif before is None:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as f:
                        f.write(after)
                else:
                    atomic(path,after)
            check(self.matches(name,desired.get(name)), "写入校验失败")
            if name not in desired:
                for folder in [self.root/name/"agents", self.root/name]:
                    try:
                        folder.rmdir()  # empty only
                    except OSError:
                        pass

    def execute(self, action, packages=None, profile="planning", apply=False):
        if action == "status":
            state = self.load()
            for n in sorted(NAMES):
                item = state["current"].get(n)
                if item:
                    status = item["version"] + (" 正常" if self.matches(n,item) else " 本地有改动")
                else:
                    status = "已有未接管" if (self.root/n).exists() else "未安装"
                print(n,status)
            print("可回滚次数",len(state["history"]))
            if self.pending.exists():
                print("有进行中或中断的操作，请查看团队手册")
            return
        if action == "recover":
            check(self.pending.exists(), "没有待恢复事务")
            if not apply:
                print("恢复至最后一次成功提交的状态")
                return
        else:
            check(not self.pending.exists(), "存在中断操作，请先恢复")
            state = self.load()
            result, changes = self.plan(state,action,packages,profile)
            if not changes:
                print("没有需要变更的受管文件")
                return
            if not apply:
                print("仅预览，未写入")
                return
        if apply == "ask" and input("确认执行以上操作？输入 Y 确认，其余取消 ").strip().upper() != "Y":
            print("已取消")
            return
        self.store.mkdir(parents=True,exist_ok=True)
        with exclusive(self.lock):
            if action == "recover":
                journal = json.loads(self.pending.read_bytes())
                current = self.load()["current"]
                check(current in (journal["old"],journal["new"]), "恢复基线不匹配")
                other = journal["new"] if current == journal["old"] else journal["old"]
                self.restore(other,current)
            else:
                check(self.load() == state and not self.pending.exists(), "状态变化，请重试")
                for n in changes:
                    check(n in state["current"] or not (self.root/n).exists(), "检测到同名目录")
                    check(self.matches(n,state["current"].get(n)), "检测到本地修改")
                old,new = state["current"],result["current"]
                atomic(self.pending,json.dumps(dict(old=old,new=new)).encode())
                try:
                    self.restore(old,new)
                    atomic(self.db,json.dumps(result).encode())
                except Exception:
                    self.restore(new,old)
                    self.pending.unlink()
                    raise
            self.pending.unlink()
            print("完成，文件已复核")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action",nargs="?",default="menu",
                   choices=["menu","status","install","update","rollback","recover"])
    p.add_argument("--profile",choices=PROFILES,default="planning")
    p.add_argument("--apply",action="store_true")
    p.add_argument("--online",action="store_true")
    args = p.parse_args()
    team = Team(Path.home()/".codex/skills")
    print("目标",team.root)
    if args.action == "menu":
        team.execute("status")
        print("\n1 安装资料整理   2 安装编导   3 安装提示词   4 安装完整策划")
        print("5 用本地包更新   6 GitHub 检查并更新   7 回滚上一次   8 恢复中断操作")
        choice = input("输入序号，直接回车退出 ").strip()
        if choice not in list("12345678"):
            return
        i = int(choice)-1
        args.action = (["install"]*4 + ["update","update","rollback","recover"])[i]
        if i < 4:
            args.profile = ["brief","writer","prompt","planning"][i]
        args.apply = "ask"
        args.online = choice == "6"
    packages = None
    if args.action in ("install","update"):
        packages = catalog(online() if args.online else lambda n:(BASE/n).read_bytes())
    team.execute(args.action,packages,args.profile,args.apply)


if __name__ == "__main__":
    if sys.version_info < (3,10):
        raise SystemExit("Python 3.10+ required")
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError,zipfile.BadZipFile) as exc:
        raise SystemExit(f"未完成，请检查状态和操作记录。{exc}")
