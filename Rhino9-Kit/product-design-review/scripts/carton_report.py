"""Generate a local, self-contained carton comparison report."""
import json
import sys
from pathlib import Path
from carton import transform, size


def fmt(values):
    if values is None:
        return "待确认"
    return " × ".join(f"{x:.3f}".rstrip("0").rstrip(".") for x in values)


def preview(data, plan):
    w,h,d=plan["inner"]
    shapes=[]
    def point(x,y,z):
        return (x-y)*.866,(x+y)*.45-z
    def face(points,fill,stroke):
        coords=" ".join("%.3f,%.3f"%point(*pt) for pt in points)
        return f'<polygon points="{coords}" fill="{fill}" stroke="{stroke}" stroke-width="1.4" vector-effect="non-scaling-stroke"/>'
    # Isometric illustration of occupied spaces only.
    boxes=[transform([0]*3+data["dimensions"],m["axes"],[0]*3) for m in plan["moves"]]
    for i,(move,box) in enumerate(zip(plan["moves"],boxes)):
        x,y,z=[a+b for a,b in zip(box,move["offset"])]
        a,b,c=[p+q for p,q in zip((x,y,z),size(box))]
        top=[(x,y,c),(a,y,c),(a,b,c),(x,b,c)]
        left=[(x,b,z),(a,b,z),(a,b,c),(x,b,c)]
        right=[(a,y,z),(a,b,z),(a,b,c),(a,y,c)]
        fill=['#0e948d','#ed9f4b','#557bc0'][i%3]
        shapes.append((x+y+z,face(left,fill,'white')+face(right,fill,'white')+face(top,fill,'white')))
    edges=face([(0,0,d),(w,0,d),(w,h,d),(0,h,d)],'none','#27435a')
    for x,y in [(0,0),(w,0),(0,h),(w,h)]:
        pos,v=point(x,y,d)
        edges+=f'<path d="M{pos} {v} v{d}" stroke="#27435a" stroke-width="1.4" vector-effect="non-scaling-stroke"/>'
    margin=max(w,h,d)*.08
    return f'<svg height="290" width="100%" viewBox="{-h*.866-margin} {-d-margin} {(w+h)*.866+2*margin} {d+(w+h)*.45+2*margin}"><g opacity=".83">' + ''.join(f for _,f in sorted(shapes))+'</g>'+edges+'</svg>'


def report(data, dest):
    plan=data["plans"][0]
    label="外箱" if data["wall"] is not None else "内箱"
    modes={"flat":"平放","side":"侧放","end":"端放","grid":"直排","stack":"同向叠放","reverse":"掉头叠放","cross":"交叉叠放","flip":"翻面","flip-reverse":"翻面掉头"}
    rows=[]
    for i,p in enumerate(data["plans"],1):
        style=" · ".join(modes[t] for t in p["mode"].split("-"))
        rows.append(f'<tr><td>{i}　{style}</td><td>{fmt(p["grid"])}</td><td>{fmt(p["inner"])}</td><td>{fmt(p["outer"])}</td><td>{p["cbm"]:.6f}</td><td>{p["each_cbm"]:.6f}</td></tr>')
    checked=data.get("readback_pairs")
    note="仅尺寸估算" if checked is None else f'已复读三维文件，核对 {checked} 对产品的零件包围盒和箱壁间距。未确认闭合的零件数为 {len(data["open_or_unknown"])}。'
    html=f"""<!doctype html><meta charset=utf-8><title>装箱方案对比</title>
<style>body{{margin:4% auto;max-width:1100px;background:#f2f6f8;color:#183650;font:16px/1.75 'Microsoft YaHei',sans-serif}}section{{background:white;border-radius:16px;padding:22px;margin-bottom:18px}}b,h1{{color:#09766e}}table{{width:100%;font-size:14px;border-collapse:collapse;text-align:left}}th,td{{padding:10px;border-bottom:1px solid #dae7ec}}tbody tr:first-child{{background:#def4ef}}small{{color:#546776}}</style>
<section>装箱测算　/　{data['count']} 件　/　尺寸单位 mm
<h1>候选最小{label}　{fmt(plan['outer'] or plan['inner'])}</h1>
单件尺寸　{fmt(data['dimensions'])}　·　单面余量　{fmt(data['padding'])}　·　件间净距　{data['gap']:g}　·　单侧纸板　{fmt(data['wall'])}
{preview(data,plan)}
<small>方案 1 占位示意，颜色区分单件。嵌套时占位框可重叠，实际形状以三维文件为准。</small></section>
<section><table><thead><tr><th>摆放方式</th><th>列 × 排 × 层</th><th>内尺寸</th><th>估算外尺寸</th><th>{label} m³</th><th>单件 m³</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p>{note} 方案 1 整批外包络占内箱体积 {plan['envelope_fill']:.1%}，不代表实体填充率。</p>
<small>仅比较已允许的摆放方式。未计摇盖叠厚、承重、变形和运输冲击。正式报价前请核对纸箱厂尺寸并实物试装。</small></section>"""
    with Path(dest).open("x",encoding="utf-8") as out:
        out.write(html)


if __name__=="__main__":
    path=Path(sys.argv[1])
    report(json.loads(path.read_text(encoding="utf-8-sig")),path.with_suffix(".html"))
