"""Rigid STEP assembly, free rotation or upright only. Output length is in mm."""
import argparse
import json
import math
import itertools
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import differential_evolution, minimize
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Trsf


def read_step(path):
    reader=STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError("STEP read failed")
    reader.SetSystemLengthUnit(1.0)
    if not reader.TransferRoots():
        raise ValueError("No STEP roots")
    return reader.OneShape()


def explore(shape,kind):
    it=TopExp_Explorer(shape,kind)
    while it.More():
        yield it.Current()
        it.Next()


def pose(matrix,shift=(0,0,0)):
    t=gp_Trsf()
    t.SetValues(*np.column_stack((matrix,shift)).ravel().tolist())
    return TopLoc_Location(t)


def limits(shape,matrix):
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.Moved(pose(matrix)),box,False,False)
    return np.array([box.CornerMin().Coord(),box.CornerMax().Coord()])


def supports(shape,matrix,rough):
    """Distance to finite external planes covering the full assembly projection."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    radius=float(np.max(np.abs(rough))*3+10)
    sides=[]
    for sign in (-1,1):
        values=[]
        for axis in matrix:
            n=axis*sign
            plane=gp_Pln(gp_Pnt(*(radius*n)),gp_Dir(*n))
            face=BRepBuilderAPI_MakeFace(plane,-radius,radius,-radius,radius).Face()
            dist=BRepExtrema_DistShapeShape(shape,face,1e-6)
            if not dist.IsDone():
                raise ValueError("STEP support plane check failed")
            values.append(sign*(radius-dist.Value()))
        sides.append(values)
    return np.array(sides)


def sample(shape,error):
    mesher=BRepMesh_IncrementalMesh(shape,error,False,.12,True)
    if not mesher.IsDone():
        raise ValueError("Meshing failed")
    rows=[]
    for raw in explore(shape,TopAbs_FACE):
        location=TopLoc_Location()
        cast=getattr(TopoDS,"Face_s",None) or TopoDS.Face
        mesh=BRep_Tool.Triangulation_s(cast(raw),location)
        if mesh is None:
            raise ValueError("Incomplete surface tessellation")
        transform=location.Transformation()
        rows.extend(mesh.Node(k).Transformed(transform).Coord() for k in range(1,mesh.NbNodes()+1))
    pts=np.asarray(rows)
    return pts[ConvexHull(pts).vertices]

def canonical(matrix):
    # Resolve axis permutation/sign ambiguity in favour of the source orientation.
    variants=[]
    for order in itertools.permutations(range(3)):
        a=matrix[list(order)]
        for signs in itertools.product((-1,1),repeat=3):
            b=a*np.array(signs)[:,None]
            if np.linalg.det(b)>0:
                variants.append(b)
    return max(variants,key=np.trace)


def optimize(pts,upright=False):
    # Directional support points on the convex hull determine the six planes.
    def score(m):
        return np.prod(np.ptp(pts @ m.T,axis=0))
    planar=pts[ConvexHull(pts[:,:2]).vertices,:2]
    edges=np.roll(planar,-1,axis=0)-planar
    angles=(np.arctan2(edges[:,1],edges[:,0])+np.pi/4)%(np.pi/2)-np.pi/4
    def area(t):
        x,y=np.cos(t),np.sin(t)
        return np.prod(np.ptp(planar @ [[x,-y],[y,x]],axis=0))
    flat=Rotation.from_euler('z',-min([0]+list(angles),key=area)).as_matrix()
    pool=[np.eye(3),flat]
    if not upright:
        def obj(q):
            return score(Rotation.from_euler("xyz",q).as_matrix())
        for seed in [19,41,82]:
            sol=differential_evolution(obj,[(-math.pi/2,math.pi/2)]*3,popsize=9,
                    tol=1e-7,seed=seed,maxiter=95,polish=False)
            pool.append(canonical(Rotation.from_euler('xyz',sol.x).as_matrix()))
        for m in list(pool):
            def perturb(v):
                return Rotation.from_rotvec(v).as_matrix() @ m
            sol=minimize(lambda v:score(perturb(v)),np.zeros(3),method="Powell",
                         bounds=[(-.025,.025)]*3,options=dict(xtol=1e-8,ftol=1e-10,maxiter=8))
            pool.append(perturb(sol.x))
    return [pool[0],flat,min(pool,key=score)]


def solve(path,upright=False):
    shape=read_step(path)
    if not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError("Invalid STEP geometry")
    pts=sample(shape,.04)
    matrices=optimize(pts,upright)
    dense=sample(shape,.008)
    matrices[1]=optimize(dense,True)[1]
    if not upright:
        ref=matrices[2]
        def fine(v):
            return np.prod(np.ptp(dense @ (Rotation.from_rotvec(v).as_matrix() @ ref).T,axis=0))
        fit=minimize(fine,[0.,0.,0.],method="Nelder-Mead",options=dict(xatol=1e-9,fatol=1e-3))
        matrices[2]=Rotation.from_rotvec(fit.x).as_matrix() @ ref
    else:
        matrices=matrices[:2]
    rows=[]
    for m in matrices:
        rough=limits(shape,m)
        exact=supports(shape,m,rough)
        dots=dense @ m.T
        if max(abs(exact[0]-dots.min(0)).max(),abs(exact[1]-dots.max(0)).max())>.05:
            raise ValueError("Projection and geometry disagree: review STEP surfaces")
        lo=np.minimum(exact[0],dots.min(0))
        hi=np.maximum(exact[1],dots.max(0))
        rows.append(dict(matrix=m.tolist(),low=lo.tolist(),high=hi.tolist(),
                         dimensions=(hi-lo).tolist(),volume=float(np.prod(hi-lo)/1e9),
                         discrepancy=float(np.max(np.abs((hi-lo)-np.ptp(dots,axis=0))))))
    return shape,dict(mm=True,solids=len(list(explore(shape,TopAbs_SOLID))),
                      faces=len(list(explore(shape,TopAbs_FACE))),upright_only=upright,
                      trials=rows,best=min(range(3),key=lambda i:rows[i]["volume"]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--upright",action="store_true")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    model,result=solve(args.source,args.upright)
    (args.out/"orientation.json").write_text(json.dumps(result,indent=2))
    print(result)
