"""Create a minimal offline ZIP. No user directories are read."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from team import BASE, FILES, catalog, sha


def package(target):
    contents = {}
    for name in ("ToyStudio.cmd", "TEAM.md", "catalog/team.json",
                 "catalog/skills.json", "tools/team.py"):
        contents[name] = (BASE / name).read_bytes()
    contents["ToyStudio.cmd"] = contents["ToyStudio.cmd"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    for name in catalog(lambda rel:(BASE/rel).read_bytes()):
        for rel in FILES:
            path = f"skills/{name}/{rel}"
            contents[path] = (BASE/path).read_bytes()
    catalog(contents.__getitem__)
    with ZipFile(target,"x",compression=ZIP_DEFLATED) as out:
        for name,data in sorted(contents.items()):
            out.writestr(name,data)
    with ZipFile(target) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(contents)
        catalog(archive.read)
    print(target, len(contents), sha(target.read_bytes()))


if __name__ == "__main__":
    import sys
    package(Path(sys.argv[1]) if len(sys.argv)>1 else BASE.parent/"ToyStudio-Team-v0.4.0.zip")
