# -*- coding: utf-8 -*-
"""Millimetres. Conservative part-envelope packing. Python 3 and Rhino IronPython."""
from __future__ import division
import math
import json

AXES = (1, 2, 3)


def round_up(mm, step):
    """Ignore only floating-point residue near a positive multiple, never real stock."""
    multiple = round(mm / step)
    tolerance = min(1e-8, 32 * 2.220446049250313e-16 * max(1.0, mm))
    if multiple > 0 and abs(mm - multiple * step) <= tolerance:
        return multiple * step
    return math.ceil(mm / step) * step


def number(x):
    if isinstance(x, bool) or not isinstance(x, (float, int)) or not 0 <= x <= 1000000:
        raise ValueError("Expected finite nonnegative millimetres")
    return float(x)


def vector(value):
    if isinstance(value, (float, int)):
        value = [value]*3
    if len(value) != 3:
        raise ValueError("Expected X,Y,Z")
    return [number(x) for x in value]


def bounds(parts):
    return [min(p[i] for p in parts) for i in range(3)] + [max(p[i] for p in parts) for i in range(3,6)]


def size(box):
    return [box[i+3]-box[i] for i in range(3)]


def transform(box, axes, shift):
    return [(box[abs(a)-1 + (3 if (a < 0) != high else 0)] * (1 if a>0 else -1)
             + shift[i]) for high in (False,True) for i,a in enumerate(axes)]


def volume(d):
    return d[0]*d[1]*d[2]


def separated(a,b,gap,axes=3):
    return any(max(b[i]-a[i+3],a[i]-b[i+3]) >= gap-1e-7 for i in range(axes))


def validate(parts):
    if not parts:
        raise ValueError("No geometry")
    for box in parts:
        if len(box)!=6 or not all(-1e9 < x < 1e9 for x in box) or min(size(box))<0:
            raise ValueError("Invalid part envelope")
    d=size(bounds(parts))
    if min(d)<=0 or max(d)>10000:
        raise ValueError("Unexpected size: check units, outliers and selection (limit 10 m)")
    return d


def verify(groups, inner, pad, gap):
    for i, group in enumerate(groups):
        a=bounds(group)
        if any(a[j]<pad[j]-1e-6 or a[j+3]>inner[j]-pad[j]+1e-6 for j in range(3)):
            raise ValueError("Carton boundary violation")
        for other in groups[:i]:
            if not separated(a,bounds(other),gap):
                if any(not separated(p,q,gap) for p in group for q in other):
                    raise ValueError("Overlapping part envelopes")
    return len(groups)*(len(groups)-1)//2


def carton(job):
    n=job["count"]
    if type(n) is not int or not 1<=n<=100:
        raise ValueError("Count must be 1 to 100")
    pad=vector(job["padding"])
    gap=number(job["gap"])
    wall=None if job.get("wall") is None else vector(job["wall"])
    for flag in ("turn","flip","side","nest"):
        if type(job.get(flag,False)) is not bool:
            raise ValueError(flag)
    if "parts" in job and "dimensions" in job:
        raise ValueError("Use parts or dimensions")
    parts=job["parts"] if "parts" in job else [[0,0,0]+vector(job["dimensions"])]
    d=validate(parts)
    limit=vector(job["max_outer"]) if "max_outer" in job else None
    if limit and wall is None:
        raise ValueError("Carton wall required for outer limits")
    step=number(job.get("round_to",1))
    if not step:
        raise ValueError("Rounding step must be positive")
    modes=[("flat",AXES)]
    if job.get("side"):
        modes.extend([("side",(2,3,1)),("end",(3,1,2))])
    candidates=[]
    for mode,base in modes:
        for rotated in ([False,True] if job.get("turn") else [False]):
            a,b,c=base
            if rotated:
                a,b=b,-a
            patterns=[("grid",(a,b,c),False)]
            if job.get("nest"):
                patterns.append(("stack",(a,b,c),True))
                if job.get("turn"):
                    patterns.extend([("reverse",(-a,-b,c),True),("cross",(b,-a,c),True)])
                if job.get("flip"):
                    patterns.append(("flip",(a,-b,-c),True))
                    if job.get("turn"):
                        patterns.append(("flip-reverse",(-a,b,-c),True))
            for label,second,compact in patterns:
                keys=[(a,b,c),second]
                origins=[bounds([transform(p,k,[0]*3) for p in parts]) for k in keys]
                w,h=[max(size(o)[j] for o in origins) for j in (0,1)]
                offsets=[[(w-size(o)[0])/2-o[0],(h-size(o)[1])/2-o[1],-o[2]] for o in origins]
                clouds=[[transform(p,k,t) for p in parts] for k,t in zip(keys,offsets)]
                stacks=[]
                heights=[0]
                z=0
                # Each new layer must clear the upper envelope of every preceding layer.
                for i in range(n):
                    side=i%2
                    if i:
                        z=heights[-1]+gap
                        if compact:
                            if i<=2:
                                if i==1:
                                    lift=[]
                                lift.append(max([0]+[p[5]-q[2]+gap for p in clouds[1-side]
                                                       for q in clouds[side] if not separated(p,q,gap,2)]))
                            z=max(stacks[-1][1]+lift[1-side], heights[i-1]+gap if i>1 else 0)
                    stacks.append((side,z))
                    heights.append(max(heights[-1],z+size(origins[side])[2]))
                for nx in range(1,n+1):
                    for ny in range(1,1+(n+nx-1)//nx):
                        level=(n+nx*ny-1)//(nx*ny)
                        if nx*ny>n and nx>1 and ny>1 and (ny-1)*nx>=n:
                            continue
                        if compact and level==1:
                            continue
                        used=[nx*w+(nx-1)*gap,ny*h+(ny-1)*gap,heights[level]]
                        inner=[round_up(used[j]+2*pad[j],step) for j in range(3)]
                        outer=None if wall is None else [inner[j]+2*wall[j] for j in range(3)]
                        if limit and any(x>y for x,y in zip(outer,limit)):
                            continue
                        dim=outer or inner
                        cbm=volume(dim)/1e9
                        result=dict(mode=mode+"-"+label,grid=[nx,ny,level],used=used,inner=inner,
                                    outer=outer,cbm=cbm,each_cbm=cbm/n,
                                    envelope_fill=volume(used)/volume(inner),axes=keys)
                        candidates.append(((cbm,max(dim),level),result,stacks,offsets,w,h))
    if not candidates:
        raise ValueError("No tested layout fits limits")
    best=[]
    seen=set()
    for score,item,stacks,offsets,w,h in sorted(candidates,key=lambda x:x[0]):
        x,y,z=item["outer"] or item["inner"]
        key=(min(x,y),max(x,y),z)
        if key in seen:
            continue
        seen.add(key)
        nx,ny,nz=item["grid"]
        placed=[]
        moves=[]
        for i in range(n):
            kind,z=stacks[i//(nx*ny)]
            pos=[(i%nx)*(w+gap),(i//nx%ny)*(h+gap),z]
            t=[pad[j]+pos[j]+offsets[kind][j] for j in range(3)]
            axes=item["axes"][kind]
            moves.append(dict(axes=axes,offset=t))
            placed.append([transform(p,axes,t) for p in parts])
        item["pairs"]=verify(placed,item["inner"],pad,gap)
        item["moves"]=moves
        best.append(item)
        if len(best)==5:
            break
    return dict(unit="mm",count=n,dimensions=d,padding=pad,wall=wall,gap=gap,
                cbm_basis="outer" if wall is not None else "inner",plans=best)
