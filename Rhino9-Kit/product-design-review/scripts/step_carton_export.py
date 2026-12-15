"""Write a STEP assembly plus 12 carton edges and a dimensioned technical SVG."""
import json
import math
import sys
from pathlib import Path
import numpy as np
from carton import round_up
from step_box import (TopoDS, TopLoc_Location, BRepMesh_IncrementalMesh, read_step, explore,
                      TopAbs_SOLID, pose, limits, supports, IFSelect_RetDone)
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepAdaptor import BRepAdaptor_Curve


def lines(model,normal):
    BRepMesh_IncrementalMesh(model,.12,False,.16,True)
    engine=HLRBRep_PolyAlgo()
    engine.Load(model)
    engine.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(*normal),gp_Dir(1,0,0))))
    engine.Update()
    hlr=HLRBRep_PolyHLRToShape()
    hlr.Update(engine)
    path=[]
    cast=getattr(TopoDS,"Edge_s",None) or TopoDS.Edge
    for group in [hlr.VCompound(),hlr.OutLineVCompound()]:
        if group.IsNull():
            continue
        for edge in explore(group,TopAbs_EDGE):
            c=BRepAdaptor_Curve(cast(edge))
            a=c.Value(c.FirstParameter())
            b=c.Value(c.LastParameter())
            path.append("M%.3f %.3fL%.3f %.3f"%(a.X(),-a.Y(),b.X(),-b.Y()))
    if not path:
        raise ValueError("Missing projection")
    return ''.join(path)


def export(source,folder,trial,inner):
    data=json.loads((folder/"orientation.json").read_text())
    row=data['trials'][trial]
    dims=np.array(row['dimensions'])
    matrix=np.array(row["matrix"])
    inner=np.asarray(inner,dtype=float)
    gap=(inner-dims)/2
    if (inner.shape != (3,) or not np.all(np.isfinite(inner)) or min(inner)<=0 or
            any(round_up(float(d),float(x)) > x for d,x in zip(dims,inner))):
        raise ValueError("Carton too small")
    gap=np.maximum(gap,0)
    original=read_step(source)
    verified=supports(original,matrix,limits(original,matrix))
    if not np.allclose(verified,[row['low'],row['high']],atol=.01,rtol=0):
        raise ValueError("Source does not match calculation")
    actual=verified+gap-np.array(row['low'])
    if np.any(actual[0]<-1e-8) or np.any(actual[1]>inner+1e-8):
        raise ValueError("Source exceeds inner bounds")
    assembly=original.Moved(pose(matrix,gap-np.array(row["low"])))
    name=folder/("layout-"+str(trial))
    write_layout(assembly,inner,name.with_suffix(".step"),data["solids"])
    draw_layout(assembly,inner,name,dims,gap)


def write_layout(assembly,inner,stp,solids):
    name=stp.with_suffix("")
    if stp.exists() or name.with_suffix(".svg").exists():
        raise ValueError("Use new output names")
    wire=TopoDS_Compound()
    builder=BRep_Builder()
    builder.MakeCompound(wire)
    for k in range(3):
        for i in range(4):
            a=np.zeros(3)
            a[(k+1)%3]=(i%2)*inner[(k+1)%3]
            a[(k+2)%3]=(i//2)*inner[(k+2)%3]
            b=a.copy()
            b[k]=inner[k]
            builder.Add(wire,BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
    writer=STEPControl_Writer()
    for part in (assembly,wire):
        if writer.Transfer(part,STEPControl_AsIs)!=IFSelect_RetDone:
            raise ValueError("Cannot transfer STEP")
    if writer.Write(str(stp))!=IFSelect_RetDone:
        raise ValueError("Cannot export STEP")
    reread=read_step(stp)
    if len(list(explore(reread,TopAbs_SOLID)))!=solids:
        raise ValueError("Solid count changed")
    if not np.allclose(supports(reread,np.eye(3),limits(reread,np.eye(3))),[np.zeros(3),inner],atol=.02,rtol=0):
        raise ValueError("STEP readback failed")
def draw_layout(assembly,inner,name,dims,gap):
    def fmt(a):
        return ' × '.join(f'{v:.2f}'.rstrip('0').rstrip('.') for v in a)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="700" viewBox="0 0 1100 700"><rect width="100%" height="100%" fill="#f5f8fa"/><g font-family="Microsoft YaHei,sans-serif" fill="#17374e">',
         f'<text x="44" y="58" font-size="28">装箱试样　/　内箱 {fmt(inner)} mm</text>',
         f'<text x="44" y="101" font-size="19">整件占用 {fmt(dims)} mm　·　居中后各轴单面余量 {fmt(gap)} mm</text>']
    for x,h,normal,title in [(36,inner[1],(0,0,1),'俯视'),(570,inner[2],(0,-1,0),'侧视')]:
        w=inner[0]
        s=min(485/w,445/h)
        path=lines(assembly,normal)
        svg.extend([f'<text x="{x}" y="164" font-size="20">{title}　{fmt([w,h])} mm</text>',
                    f'<g transform="translate({x}, {405+h*s/2}) scale({s})">',
                    f'<rect x="0" y="{-h}" width="{w}" height="{h}" fill="white" stroke="#da7745" stroke-dasharray="6 3" stroke-width="{2/s}"/>',
                    f'<path d="{path}" fill="none" stroke="#14676f" stroke-width="{1.25/s}" stroke-linecap="round"/></g>'])
    svg.append('<text x="44" y="675" font-size="16">橙色虚线为纸箱内壁　·　尺寸未计纸板厚度　·　包装量产前需实物试装</text></g></svg>')
    name.with_suffix(".svg").write_text(''.join(svg),encoding="utf-8")


if __name__=="__main__":
    export(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),list(map(float,sys.argv[4:7])))
