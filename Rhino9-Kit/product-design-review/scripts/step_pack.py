"""Rigid STEP packing. Straight top loading, conservative advancement in mm."""
import itertools
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from OCP.BRep import BRep_Builder
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.TopoDS import TopoDS_Compound
from carton import number, vector, round_up
from step_box import (BRepCheck_Analyzer, TopAbs_FACE, TopAbs_SOLID, explore,
                      read_step, limits, supports, pose)
from step_carton_export import write_layout

# Keep kernel tolerances away from a zero-distance contact.
RESERVE = .001
I = np.eye(3)


def distance(a, b):
    query = BRepExtrema_DistShapeShape()
    query.SetMultiThread(True)
    query.SetDeflection(1e-6)
    query.LoadS1(a)
    query.LoadS2(b)
    query.Perform()
    if not query.IsDone() or not math.isfinite(query.Value()):
        raise ValueError("Solid distance calculation failed")
    return 0. if query.InnerSolution() else query.Value()


def solid_distance(a, b):
    # Test each solid, including a small body entirely inside a larger one.
    left, right = [list(explore(item, TopAbs_SOLID)) for item in (a, b)]
    if not left or not right:
        raise ValueError("Missing closed solids")
    if len(left)==len(right)==1:
        return distance(left[0],right[0])
    # A lower bound from enclosing boxes may only skip a pair once a closer
    # true distance is known. Never use a box overlap as a collision verdict.
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    def enclosed(s):
        box=Bnd_Box()
        BRepBndLib.Add_s(s,box,False)
        return box
    boxes=[enclosed(s) for s in left+right]
    pairs=sorted((boxes[i].Distance(boxes[len(left)+j]),i,j)
                 for i in range(len(left)) for j in range(len(right)))
    best=math.inf
    for bound,i,j in pairs:
        if bound>=best:
            break
        best=min(best,distance(left[i],right[j]))
    return best


@dataclass
class Item:
    name: str
    shape: object
    size: np.ndarray
    solids: int
    faces: int
    rotation: str = "upright"

    def orient(self, kind):
        matrix = {"reverse":np.diag([-1,-1,1]), "flip":np.diag([1,-1,-1]),
                  "cross":np.array([[0,-1,0],[1,0,0],[0,0,1]])}[kind]
        offset = np.maximum(0,-matrix @ self.size)
        return Item(self.name,self.shape.Moved(pose(matrix,offset)),
                    np.abs(matrix @ self.size),self.solids,self.faces,kind)


def prepare(shape, name):
    solids = list(explore(shape,TopAbs_SOLID))
    if (not solids or not BRepCheck_Analyzer(shape).IsValid()
            or sum(len(list(explore(s,TopAbs_FACE))) for s in solids)
            != len(list(explore(shape,TopAbs_FACE)))):
        raise ValueError("Use valid solid STEP files without loose surfaces")
    rough = limits(shape,I)
    exact = supports(shape,I,rough)
    size = exact[1]-exact[0]
    if not np.all(np.isfinite(size)) or min(size)<=0 or max(size)>10000:
        raise ValueError("Check units and geometry")
    return Item(name,shape.Moved(pose(I,-exact[0])),size,len(solids),
                len(list(explore(shape,TopAbs_FACE))))


def approach(bottom, top, xy, gap):
    """Lowest verified Z obtained by lowering one body from above the other."""
    z = float(bottom.size[2]+gap)
    for _ in range(64):
        d = solid_distance(bottom.shape,top.shape.Moved(pose(I,(*xy,z))))
        if d < gap-1e-7:
            raise ValueError("Clearance below required margin")
        # Translation by h reduces closest distance by at most h.
        step = d-gap-RESERVE
        if step < .002 or z<=0:
            break
        z = max(0.,z-step)
    return z


def stack(items, gap, nested, cache, stagger=0):
    width = np.max([i.size[:2] for i in items],axis=0)
    result = []
    for idx,item in enumerate(items):
        xy = (width-item.size[:2])/2
        if idx%2:
            xy[0] += stagger*width[0]
        z = 0.
        for prev,base in reversed(result):
            if z >= base[2]+prev.size[2]+gap:
                continue
            if nested:
                delta = tuple(xy-base[:2])
                key = (prev.name,prev.rotation,item.name,item.rotation,delta)
                if key not in cache:
                    cache[key] = approach(prev,item,delta,gap)
                height = cache[key]
            else:
                height = prev.size[2]+gap
            z = max(z,base[2]+height)
        result.append((item,np.array([*xy,z])))
    return result


def spans(placed):
    return np.max([xyz+item.size for item,xyz in placed],axis=0)


def layout(items, job):
    if not 1<=len(items)<=24:
        raise ValueError("STEP search supports 1 to 24 rigid units")
    pad = np.array(vector(job["padding"]))
    gap = max(number(job["gap"]),RESERVE)
    step = number(job.get("round_to",1))
    wall = None if job.get("wall") is None else np.array(vector(job["wall"]))
    limit = job.get("max_outer")
    if not step or (limit is not None and wall is None):
        raise ValueError("Check rounding and wall thickness")
    for key in ("nest","turn","flip","stagger"):
        if type(job.get(key,False)) is not bool:
            raise ValueError(key)
    patterns = [("grid",None,False,0)]
    nesting_skipped = bool(job.get("nest") and max(i.faces for i in items)**2>10000)
    if job.get("nest") and not nesting_skipped:
        angles = [None]
        if job.get("turn"):
            angles.extend(["reverse","cross"])
        if job.get("flip"):
            angles.append("flip")
        for angle in angles:
            for dx in ([0,.1] if job.get("stagger") else [0]):
                patterns.append((angle or "upright",angle,True,dx))
    choices,cache = [],{}
    orders = [items]
    if len(set(i.name for i in items))>1:
        orders += [sorted(items,key=lambda i:-np.prod(i.size)),items[::-1]]
    for order in orders:
        for height in range(1,len(order)+1):
            for label,angle,nested,dx in patterns:
                if height==1 and nested:
                    continue
                columns = []
                for first in range(0,len(order),height):
                    parts = [v.orient(angle) if angle and j%2 else v
                             for j,v in enumerate(order[first:first+height])]
                    columns.append(stack(parts,gap,nested,cache,dx))
                for nx in range(1,len(columns)+1):
                    placed = []
                    y = 0.
                    for start in range(0,len(columns),nx):
                        x,depth = 0.,0.
                        for column in columns[start:start+nx]:
                            placed.extend((v,t+[x,y,0]) for v,t in column)
                            extent = spans(column)
                            x += extent[0]+gap
                            depth = max(depth,extent[1])
                        y += depth+gap
                    used = spans(placed)
                    inner = np.array([round_up(float(x),step) for x in used+2*pad])
                    outer = None if wall is None else inner+2*wall
                    if limit is not None and np.any(outer>vector(limit)):
                        continue
                    dim = inner if outer is None else outer
                    cbm = float(np.prod(dim)/1e9)
                    info = dict(mode=label,stagger=dx,inner=inner.tolist(),
                                outer=None if outer is None else outer.tolist(),
                                used=used.tolist(),cbm=cbm,columns=len(columns))
                    choices.append(((cbm,max(dim)),info,placed))
    if not choices:
        raise ValueError("No tested layout fits limits")
    _,info,placed = min(choices,key=lambda c:c[0])
    assembly = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(assembly)
    moves,shapes = [],[]
    for item,xyz in placed:
        offset = xyz+pad
        if np.any(xyz < -1e-8) or np.any(offset+item.size+pad > np.array(info["inner"])+1e-8):
            raise ValueError("Carton boundary violation")
        part = item.shape.Moved(pose(I,offset))
        builder.Add(assembly,part)
        shapes.append(part)
        moves.append(dict(item=item.name,rotation=item.rotation,lower_mm=offset.tolist()))
    clearances = []
    solid_pairs = 0
    for a,b in itertools.combinations(range(len(shapes)),2):
        first,p = placed[a]
        second,q = placed[b]
        lower = float(np.linalg.norm(np.maximum(0,np.maximum(q-p-first.size,p-q-second.size))))
        if lower >= gap-1e-7:
            clearances.append(lower)
        else:
            clearances.append(solid_distance(shapes[a],shapes[b]))
            solid_pairs += 1
    if clearances and min(clearances)<gap-1e-7:
        raise ValueError("Final placement failed solid clearance")
    base = [x["cbm"] for _,x,_ in choices if x["mode"]=="grid"]
    info.update(unit="mm",moves=moves,gap=gap,padding=pad.tolist(),
                wall=None if wall is None else wall.tolist(),pairs=len(clearances),
                minimum_clearance=min(clearances,default=None),grid_cbm=min(base,default=None),
                solid_pairs=solid_pairs,nesting_skipped_for_complexity=nesting_skipped,
                cbm_basis="inner" if wall is None else "outer",trials=len(choices),
                solids=sum(i.solids for i in items))
    return assembly,info


def run(job_file, out):
    job = json.loads(job_file.read_text(encoding="utf-8-sig"))
    if out.exists():
        raise FileExistsError(out)
    allowed={"items","nest","flip","turn","stagger","padding","gap","wall","round_to","max_outer"}
    if set(job)-allowed:
        raise ValueError("Unsupported constraint: "+str(sorted(set(job)-allowed)))
    items = []
    for i,row in enumerate(job["items"]):
        if set(row)-{"file","count"}:
            raise ValueError("Unexpected item constraint")
        count = row.get("count",1)
        if type(count) is not int or not 1<=count<=24-len(items):
            raise ValueError("Invalid item count")
        shape = read_step(job_file.parent / row["file"])
        items.extend([prepare(shape,str(i+1))]*count)
    assembly,info = layout(items,job)
    out.mkdir(parents=True)
    write_layout(assembly,np.array(info["inner"]),out/"packed.step",info["solids"])
    (out/"packed.json").write_text(json.dumps(info,indent=2))
    print(json.dumps(info))


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
