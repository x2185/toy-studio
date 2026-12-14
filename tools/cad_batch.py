"""Run trusted GH definitions in separate Rhino sessions, resuming verified outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid

SCRIPT = Path(__file__).with_name("cad") / "solve.py"
FILES = ("design.gh", "model.3dm", "result.json")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def launch(exe, folder, timeout):
    macro = '-_RunPythonScript "{}" _-Exit'.format(folder / "solve.py")
    command = f'"{exe}" /nosplash /notemplate /runscript="{macro.replace(chr(34), chr(34)*2)}"'
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    with subprocess.Popen(command, startupinfo=startup) as child:
        try:
            code = child.wait(timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            child.kill()
            child.wait()
            raise
    if code:
        raise RuntimeError(f"Rhino exit {code}")


def run(exe, source, base, output, cases, timeout=240, runner=launch):
    if not isinstance(cases, list) or not cases or not all(
        isinstance(row, list) and row and all(type(x) is int and abs(x) <= 2147483647
                                              for x in row) for row in cases
    ):
        raise ValueError("需要非空整数滑块数组")
    if exe.name.lower() != "rhino.exe" or not exe.is_file() or timeout < 1:
        raise ValueError("检查 Rhino 路径和超时")
    inputs = {name: digest(p) for name, p in
              [("source.gh", source), ("base.3dm", base), ("solve.py", SCRIPT)]}
    output.mkdir(exist_ok=True, parents=True)
    failed = 0
    for values in cases:
        job = dict(inputs=inputs, values=values, engine=digest(exe))
        data = json.dumps(job, sort_keys=True)
        key = hashlib.sha256(data.encode()).hexdigest()[:20]
        target = output / key
        try:
            if target.exists():
                receipt = json.loads((target / "receipt.json").read_text())
                if receipt != dict(job=job, files={f:digest(target / f) for f in FILES}):
                    raise ValueError("已有文件变化，请保留原目录并换输出目录")
                print(values, "verified", target)
                continue
            with tempfile.TemporaryDirectory(prefix="toy-gh-") as tmp:
                folder = Path(tmp)
                for name, p in zip(inputs, (source, base, SCRIPT)):
                    shutil.copyfile(p, folder / name)
                    if digest(folder / name) != inputs[name]:
                        raise ValueError("输入发生变化")
                (folder / "input.json").write_text(data)
                runner(exe, folder, timeout)
                result = json.loads((folder / "result.json").read_text())
                if "error" in result or result.get("parts", 0) < 1:
                    raise ValueError(result)
                pending = output / (".pending-" + uuid.uuid4().hex)
                pending.mkdir()
                for f in FILES:
                    shutil.copyfile(folder / f, pending / f)
                receipt = dict(job=job, files={f:digest(pending / f) for f in FILES})
                (pending / "receipt.json").write_text(json.dumps(receipt))
                pending.rename(target)
                print(values, "saved", target)
        except Exception as error:
            failed += 1
            log = output / (key + "-" + uuid.uuid4().hex + ".error.txt")
            log.write_text(data + "\n" + repr(error), encoding="utf-8")
            print(values, "failed", error, log)
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("exe", "source", "base", "output", "cases"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--timeout", type=int, default=240)
    a = parser.parse_args()
    raise SystemExit(bool(run(a.exe.resolve(), a.source, a.base, a.output,
                              json.loads(a.cases.read_text(encoding="utf-8-sig")), a.timeout)))
