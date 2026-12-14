"""Offline plan and elevation studies for a symmetric enclosure."""
import argparse
import json
import math
import tempfile
import shutil
from pathlib import Path

# station radii as percentages of half width and half height, front to back
STYLES = [
    ("软萌胶囊", "圆润车头罩", "前段快速放宽，主体饱满", "检查前端是否遮挡相邻部件",
     [55,91,100,100,91,55], [47,90,100,100,90,47]),
    ("飞行竞速", "滑行玩具尾罩", "尖头、后掠肩线、高尾", "检查尾部突出量与轮组间隙",
     [16,35,53,76,100,64], [20,36,56,78,100,69]),
    ("仿生水滴", "潜水玩具外壳", "前宽后收，背峰靠前", "检查尾端内部空间",
     [36,100,91,65,38,18], [39,100,82,57,33,16]),
    ("机械分段", "工程车动力罩", "双肩夹腰，中段留出分色带", "检查收腰处壁厚与分件",
     [68,100,69,69,100,68], [75,100,62,62,100,75]),
    ("低趴运动", "遥控车顶罩", "中部展宽，前后压低", "检查内部最高零件",
     [62,76,100,100,76,62], [17,45,100,90,38,22]),
    ("极简直筒", "模块化收纳壳", "长直侧壁，端部短收口", "检查平直段与端面的过渡",
     [87,100,100,100,100,87], [86,100,100,100,100,86]),
]


def build(out, size):
    if len(size) != 3 or not all(math.isfinite(v) and 1 <= v <= 10000 for v in size):
        raise ValueError("请用毫米指定长度、宽度、高度，范围 1–10000")
    length, width, height = size
    scale = min(410 / length, 110 / max(width, height))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 1290">',
           '<rect width="100%" height="100%" fill="#edf2f3"/>',
           '<g font-family="Microsoft YaHei,sans-serif" fill="#16384b">',
           f'<text x="36" y="46" font-size="24">外壳形态研究　{length:g} × {width:g} × {height:g} mm　/　左前右后　/　俯视 + 侧视</text>']
    profiles = []
    for i, (name, case, idea, risk, w, h) in enumerate(STYLES):
        rows = [[length*j/5, width*u/200, height*v/200]
                for j, (u, v) in enumerate(zip(w, h))]
        profiles.append(rows)
        svg.extend([f'<g transform="translate({30+550*(i%2)} {75+400*(i//2)})">',
                    '<rect width="530" height="380" rx="15" fill="white"/>',
                    f'<text x="25" y="38" font-size="22">0{i+1}　{name}　·　{case}</text>'])
        for axis, cy, color in [(1, 113, "#167d82"), (2, 239, "#315982")]:
            pts = [(265+r[0]*scale-length*scale/2, cy-sign*r[axis]*scale)
                   for sign in (1,-1) for r in rows[::sign]]
            coords = " ".join(f"{x:.3f},{y:.3f}" for x,y in pts)
            svg.append(f'<polygon points="{coords}" fill="{color}" fill-opacity=".14" stroke="{color}" stroke-width="2"/>')
            for (x,y), (_,z) in zip(pts[:6], reversed(pts[6:])):
                svg.append(f'<path d="M{x},{y} V{z}" stroke="{color}" stroke-opacity=".45"/>')
        svg.extend([f'<text x="25" y="326" font-size="17">{idea}</text>',
                    f'<text x="25" y="356" fill="#84512a" font-size="16">{risk}</text></g>'])
    out.mkdir(parents=True, exist_ok=False)
    (out/"forms.svg").write_text("\n".join(svg + ["</g></svg>"]), encoding="utf-8")
    (out/"sections.json").write_text(json.dumps(profiles))
    code = "profiles = " + repr(profiles) + "\n" + Path(__file__).with_name("cad").joinpath("shell.txt").read_text()
    (out/"shell.py").write_text(code, encoding="ascii")
    (out/"cases.json").write_text(json.dumps([[i+1,100] for i in range(len(profiles))]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("size", nargs=3, type=float)
    p.add_argument("--rhino", type=Path)
    args = p.parse_args()
    build(args.output, args.size)
    if args.rhino:
        from tools.cad_batch import launch
        with tempfile.TemporaryDirectory(prefix="toy-form-") as tmp:
            folder = Path(tmp)
            shutil.copyfile(Path(__file__).with_name("cad")/"build.py", folder/"solve.py")
            shutil.copyfile(args.output/"shell.py", folder/"shell.py")
            launch(args.rhino.resolve(), folder, 120)
            if (folder/"error.txt").exists():
                raise RuntimeError((folder/"error.txt").read_text())
            for name in ("shell.gh", "blank.3dm"):
                shutil.copyfile(folder/name, args.output/name)
