"""Offline STEP revision review. Input pairs are in the same mm datum."""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from step_box import explore, limits, read_step

HERE = Path(__file__).parent


def export_copy(parts, path):
    """Write a new STEP, reread and check closed parts and bounding coordinates."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    writer = STEPControl_Writer()
    expected = []
    for part in parts:
        if part.ShapeType() != TopAbs_SOLID or not BRepCheck_Analyzer(part).IsValid():
            raise ValueError("Expected a valid solid per part")
        expected.append(limits(part, np.eye(3)))
        if writer.Transfer(part, STEPControl_AsIs) != IFSelect_RetDone:
            raise ValueError("Part transfer failed")
    if not expected or writer.Write(str(path)) != IFSelect_RetDone:
        raise ValueError("STEP export failed")
    result = list(explore(read_step(path), TopAbs_SOLID))
    if len(result) != len(expected):
        raise ValueError("Solid count changed")
    for part, target in zip(result, expected):
        if not BRepCheck_Analyzer(part).IsValid() or not np.allclose(
                limits(part, np.eye(3)), target, atol=.01, rtol=0):
            raise ValueError("Check exported STEP geometry and order")
    return result


def planar_patch(face, vertices, indices):
    """Recover planar preview only, checking classified triangles against CAD area."""
    from scipy.spatial import Delaunay
    from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Line
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_IN
    from OCP.gp import gp_Pnt
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    surface = BRepAdaptor_Surface(face)
    if surface.GetType() != GeomAbs_Plane:
        raise ValueError("Missing nonplanar mesh")
    normal = np.array(surface.Plane().Axis().Direction().Coord())
    points = []
    edge_cast = getattr(TopoDS, "Edge_s", None) or TopoDS.Edge
    for edge in explore(face, TopAbs_EDGE):
        curve = BRepAdaptor_Curve(edge_cast(edge))
        count = 2 if curve.GetType() == GeomAbs_Line else 97
        points.extend(curve.Value(t).Coord() for t in np.linspace(
            curve.FirstParameter(), curve.LastParameter(), count))
    pts = np.unique(np.round(points, 6), axis=0)
    triangles = Delaunay(np.delete(pts, np.abs(normal).argmax(), axis=1))
    area = 0
    for ids in triangles.simplices:
        a, b, c = pts[ids]
        test = BRepClass_FaceClassifier(face, gp_Pnt(*((a+b+c)/3)), 1e-7)
        if test.State() != TopAbs_IN:
            continue
        cross = np.cross(b-a, c-a)
        area += np.linalg.norm(cross)/2
        if (cross @ normal < 0) != (face.Orientation() == TopAbs_REVERSED):
            ids = ids[::-1]
        indices.extend((ids + len(vertices)).tolist())
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, props)
    if not area or not np.isclose(area, props.Mass(), rtol=.001):
        raise ValueError("Missing face mesh, area check failed")
    vertices.extend(pts.tolist())


def mesh(shape):
    if not BRepMesh_IncrementalMesh(shape, .1, False, .23, True).IsDone():
        raise ValueError("Meshing failed")
    vertices, indices = [], []
    cast = getattr(TopoDS, "Face_s", None) or TopoDS.Face
    for face in explore(shape, TopAbs_FACE):
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(cast(face), loc)
        if tri is None:
            planar_patch(cast(face), vertices, indices)
            continue
        offset = len(vertices) - 1
        tr = loc.Transformation()
        vertices.extend(tri.Node(i).Transformed(tr).Coord() for i in range(1, tri.NbNodes()+1))
        flip = face.Orientation() == TopAbs_REVERSED
        for i in range(1, tri.NbTriangles()+1):
            ids = tri.Triangle(i).Get()
            indices.extend(offset+j for j in (ids[::-1] if flip else ids))
    if not indices:
        raise ValueError("Empty geometry")
    return [np.round(vertices, 4).ravel().tolist(), indices]


def review(path, title, pairs, pending):
    """Each pair includes label, before, after, note, separation vector in mm."""
    rows = []
    for label, before, after, note, vector in pairs:
        if len(vector) != 3 or not np.isfinite(vector).all():
            raise ValueError("Expected XYZ offset")
        rows.append([label, mesh(before), mesh(after), note, list(vector)])
    if not rows:
        raise ValueError("No parts")
    data = json.dumps([title, rows, pending], ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode()
    packed = base64.b64encode(gzip.compress(data, compresslevel=4)).decode()
    html = (HERE / "review_view.html").read_text(encoding="utf-8-sig")
    html = html.replace("__ENGINE__", (HERE / "review_engine.js").read_text(encoding="utf8"))
    html = html.replace("__DATA__", packed)
    license_text = (HERE / "three-LICENSE.txt").read_text(encoding="utf8")
    with Path(path).open("x", encoding="utf8") as out:
        out.write(html + "\n<!-- " + license_text + " -->")
