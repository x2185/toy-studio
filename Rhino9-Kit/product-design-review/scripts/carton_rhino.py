# -*- coding: utf-8 -*-
"""Load alongside carton.py from the skill. No active-document writes."""
from __future__ import division
import os
import io
import json
import Rhino
import Rhino.Geometry as R
import System


def materialize(geometries, units, job, folder):
    if os.path.exists(folder):
        raise ValueError("Choose a new output directory")
    if str(units) in ("None","Unset","CustomUnits"):
        raise ValueError("Confirm model units")
    factor=Rhino.RhinoMath.UnitScale(units,Rhino.UnitSystem.Millimeters)
    parts=[]
    source=[]
    warnings=[]
    for i,original in enumerate(geometries):
        if not isinstance(original,(R.Brep,R.Mesh,R.Extrusion,R.Surface,R.SubD)) or not original.IsValid:
            raise ValueError("Unsupported object %s. Resolve blocks and select physical parts only."%i)
        g=original.Duplicate()
        if factor!=1 and not g.Transform(R.Transform.Scale(R.Point3d.Origin,factor)):
            raise ValueError("Unit conversion failed")
        box=g.GetBoundingBox(True)
        if not box.IsValid:
            raise ValueError("Invalid bounds")
        if not getattr(g,'IsSolid',False):
            warnings.append(i+1)
        parts.append([v for p in (box.Min,box.Max) for v in (p.X,p.Y,p.Z)])
        source.append(g)
    if "parts" in job or "dimensions" in job:
        raise ValueError("Model supplies its own geometry")
    result=carton(dict(job,parts=parts))
    result.update(part_count=len(parts),open_or_unknown=warnings,source_unit=str(units))
    plan=result['plans'][0]
    out=Rhino.FileIO.File3dm()
    out.Settings.ModelUnitSystem=Rhino.UnitSystem.Millimeters
    def add_layer(name, rgb):
        layer=Rhino.DocObjects.Layer()
        layer.Name=name
        layer.Color=System.Drawing.Color.FromArgb(*rgb)
        out.AllLayers.Add(layer)
        idx=next((l.Index for l in out.AllLayers if l.Name==name),-1)
        if idx<0:
            raise ValueError("Layer creation failed")
        attr=Rhino.DocObjects.ObjectAttributes()
        attr.LayerIndex=idx
        return attr
    def add(g,attr):
        method=next((v for k,v in [('Brep','AddBrep'),('Mesh','AddMesh'),('Extrusion','AddExtrusion'),
                    ('Surface','AddSurface'),('SubD','AddSubD'),('LineCurve','AddCurve')]
                    if g.GetType().Name==k),None)
        if not method and isinstance(g,R.Surface):
            method='AddSurface'
        if not method or getattr(out.Objects,method)(g,attr)==System.Guid.Empty:
            raise ValueError("Object creation failed")
    for i,move in enumerate(plan['moves']):
        t=R.Transform.Identity
        for axis,a in enumerate(move["axes"]):
            for j in range(3):
                t[axis,j]=(1.0 if a>0 else -1.0) if j==abs(a)-1 else 0.0
            t[axis,3]=move["offset"][axis]
        attr=add_layer("Product-%03d"%(i+1),[(28,119,154),(222,126,41),(43,147,112)][i%3])
        for original in source:
            g=original.Duplicate()
            if not g.Transform(t) or not g.IsValid:
                raise ValueError("Placement failed")
            add(g,attr)
    for name,wall,rgb in [('Inner',[0,0,0],(25,58,80)),('Outer',result['wall'],(187,72,64))]:
        if wall is None:
            continue
        lo=R.Point3d(*[-x for x in wall])
        hi=R.Point3d(*[x+y for x,y in zip(plan['inner'],wall)])
        attr=add_layer(name,rgb)
        for edge in R.BoundingBox(lo,hi).GetEdges():
            add(R.LineCurve(edge),attr)
    os.makedirs(folder)
    dest=os.path.join(folder,'packing.3dm')
    if not out.Write(dest,int(Rhino.RhinoApp.ExeVersion)):
        raise IOError("Could not write packing.3dm")
    read=Rhino.FileIO.File3dm.Read(dest)
    count=len(parts)
    if not read or read.Objects.Count!=len(source)*job["count"]+12*(1+int(result["wall"] is not None)):
        raise ValueError("File object count mismatch")
    objects=list(read.Objects)
    placed=[]
    for i,move in enumerate(plan['moves']):
        group=[]
        for j,p in enumerate(parts):
            g=objects[i*count+j].Geometry
            box=g.GetBoundingBox(True)
            actual=[v for pt in (box.Min,box.Max) for v in (pt.X,pt.Y,pt.Z)]
            expected=transform(p,move["axes"],move["offset"])
            if not g.IsValid or max(abs(x-y) for x,y in zip(actual,expected))>0.01:
                raise ValueError("Readback geometry mismatch")
            group.append(actual)
        placed.append(group)
    result["readback_pairs"]=verify(placed,plan["inner"],result["padding"],result["gap"])
    with io.open(os.path.join(folder,'packing.json'),'w',encoding='utf-8') as f:
        f.write(u"{}".format(json.dumps(result,indent=2)))
    return result


def packing_selection(token,job,folder):
    state=check_selection(token)
    doc=Rhino.RhinoDoc.ActiveDoc
    items=[doc.Objects.FindId(System.Guid(r['id'])).Geometry.Duplicate() for r in state['selection']]
    check_selection(token)
    return materialize(items,doc.ModelUnitSystem,job,folder)


def packing_file(path,job,folder):
    if Rhino.FileIO.File3dm.ReadArchiveVersion(path)>int(Rhino.RhinoApp.ExeVersion)*10:
        raise ValueError("Use a compatible Rhino version")
    m=Rhino.FileIO.File3dm.Read(path)
    if not m or any(o.Attributes.IsInstanceDefinitionObject for o in m.Objects):
        raise ValueError("Invalid model or block definitions")
    return materialize([o.Geometry for o in m.Objects],m.Settings.ModelUnitSystem,job,folder)
