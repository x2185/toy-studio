# Rhino 7 IronPython. Only run on a private copy of a trusted definition.
import os, json, traceback, clr, System, Rhino
import rhinoscriptsyntax as rs

root = os.path.dirname(__file__)
def path(name):
    return os.path.join(root, name)

def solve():
    rs.GetPlugInObject('Grasshopper').RunHeadless()
    clr.AddReference('Grasshopper')
    import Grasshopper as G
    from Grasshopper.Kernel import GH_Document, GH_DocumentIO, GH_RuntimeMessageLevel
    from Grasshopper.Kernel.Special import GH_NumberSlider
    job = json.load(open(path('input.json')))
    io = GH_DocumentIO()
    assert io.Open(path('source.gh')), 'cannot open definition'
    doc = io.Document
    server = G.Instances.DocumentServer
    GH_Document.EnableSolutions = True
    doc.Enabled = True
    server.AddDocument(doc)
    try:
        sliders = sorted([o for o in doc.Objects if isinstance(o, GH_NumberSlider)],
                         key=lambda o:o.NickName)
        assert len(sliders) == len(job['values']), 'slider count mismatch'
        for slider, value in zip(sliders, job['values']):
            slider.SetSliderValue(System.Decimal(value))
            assert float(slider.CurrentValue) == value, 'slider clipped or rounded'
        doc.NewSolution(True)
        errors = [str(msg) for obj in doc.Objects if hasattr(obj,'RuntimeMessages')
                  for msg in obj.RuntimeMessages(GH_RuntimeMessageLevel.Error)]
        if errors:
            raise ValueError(errors)
        scripts = [o for o in doc.Objects if hasattr(o,'Code')]
        assert len(scripts) == 1, 'expected one script'
        parts = [item.Value for item in scripts[0].Params.Output[1].VolatileData.AllData(True)]
        assert parts and all(b.IsValid and b.IsSolid for b in parts), 'invalid or open geometry'
        file3 = Rhino.FileIO.File3dm
        model = file3.Read(path('base.3dm'))
        n = model.Objects.Count
        for b in parts:
            model.Objects.AddBrep(b)
        assert model.Write(path('model.3dm'), 7)
        check = file3.Read(path('model.3dm'))
        assert check.Objects.Count == n + len(parts)
        return dict(parts=len(parts), total=check.Objects.Count,
                    sliders=[o.NickName for o in sliders])
    finally:
        saved = path('design.gh')
        assert GH_DocumentIO(doc).SaveQuiet(saved)
        check = GH_DocumentIO()
        assert check.Open(saved) and check.Document.ObjectCount == doc.ObjectCount
        doc.IsModified = False
        count = server.DocumentCount
        server.RemoveDocument(doc)
        assert server.DocumentCount == count - 1

try:
    result = solve()
except:
    result = dict(error=traceback.format_exc())
with open(path('result.json'), 'w') as f:
    json.dump(result, f)
