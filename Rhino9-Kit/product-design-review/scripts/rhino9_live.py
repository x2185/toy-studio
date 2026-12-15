"""Rhino Python helpers. Loading this file only defines functions."""
import hashlib
import json
import os
import re


def geometry_hash(geo):
    import Rhino
    data = geo.ToJSON(Rhino.FileIO.SerializationOptions())
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def snapshot():
    import Rhino
    doc = Rhino.RhinoDoc.ActiveDoc
    if doc is None:
        return {}
    rows = []
    for obj in doc.Objects:
        if not obj.IsSelected(True):
            continue
        sub = list(obj.GetSelectedSubObjects() or [])
        geo = obj.Geometry
        box = geo.GetBoundingBox(True)
        layer = doc.Layers[obj.Attributes.LayerIndex]
        rows.append(dict(id=str(obj.Id), layer=layer.FullPath, kind=str(obj.ObjectType),
                         sub=sorted((str(x.ComponentIndexType), x.Index) for x in sub),
                         bounds=[[pt.X, pt.Y, pt.Z] for pt in (box.Min, box.Max)],
                         digest=geometry_hash(geo), revision=int(obj.RuntimeSerialNumber),
                         editable=bool(not sub and obj.IsNormal and not obj.IsReference
                                       and not layer.IsLocked and not obj.IsInstanceDefinitionGeometry
                                       and str(obj.ObjectType) in ("Brep", "Surface", "Mesh", "Curve", "Extrusion", "SubD")
                                       and geo.IsValid and box.IsValid)))
    rows.sort(key=lambda row: row["id"])
    state = dict(version=int(Rhino.RhinoApp.ExeVersion), pid=os.getpid(),
                 document=doc.Name, serial=int(doc.RuntimeSerialNumber),
                 units=str(doc.ModelUnitSystem), tolerance=doc.ModelAbsoluteTolerance,
                 count=len(rows), selection=rows)
    state["token"] = hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest()
    return state


def check_selection(expected):
    now = snapshot()
    if not expected or now.get("token") != expected or now.get("version") != 9:
        raise ValueError("Document or selection changed. Read again.")
    if not now["selection"] or not all(r["editable"] for r in now["selection"]):
        raise ValueError("Select editable whole objects only.")
    if now["units"] in ("None", "Unset", "") or not now["tolerance"] > 0:
        raise ValueError("Check document units and tolerance.")
    return now


def publish_copy(expected, color=None):
    """Explicit opt-in for adding independent copies to a new layer in the current document."""
    import Rhino
    import System
    from System.Drawing import Color
    if color is not None and not re.match(r"^#[0-9a-fA-F]{6}\Z", color):
        raise ValueError("Use #RRGGBB")
    state = check_selection(expected)
    doc = Rhino.RhinoDoc.ActiveDoc
    layer_name = "Design-" + str(System.Guid.NewGuid())
    staged = []
    for row in state["selection"]:
        original = doc.Objects.FindId(System.Guid(row["id"]))
        geo = original.Geometry.Duplicate()
        if not geo.IsValid or geometry_hash(geo) != row["digest"]:
            raise ValueError("Failed to verify duplicate")
        attr = original.Attributes.Duplicate()
        attr.ObjectId = System.Guid.Empty
        attr.RemoveFromAllGroups()
        if color:
            attr.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
            attr.ObjectColor = Color.FromArgb(*[int(color[i:i+2], 16) for i in (1, 3, 5)])
        staged.append((geo, attr))
    check_selection(expected)
    layer = doc.Layers.Add(layer_name, Color.Gray)
    if layer < 0:
        raise RuntimeError("Could not create variant layer")
    created = []
    try:
        for geo, attr in staged:
            attr.LayerIndex = layer
            oid = doc.Objects.Add(geo, attr)
            if oid == System.Guid.Empty:
                raise RuntimeError("Add failed")
            created.append(oid)
            saved = doc.Objects.FindId(oid)
            if not saved or saved.Attributes.LayerIndex != layer or not saved.Geometry.IsValid:
                raise RuntimeError("Read-back failed")
            if color and saved.Attributes.ObjectColor.ToArgb() != attr.ObjectColor.ToArgb():
                raise RuntimeError("Object color mismatch")
        check_selection(expected)
    except Exception:
        for oid in created:
            doc.Objects.Delete(oid, True)
        doc.Layers.Delete(layer, True)
        raise
    doc.Views.Redraw()
    return dict(layer=layer_name, ids=[str(oid) for oid in created], object_color=color)
