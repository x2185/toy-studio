# Rhino 7 IronPython
import os, traceback, clr, System
import rhinoscriptsyntax as rs
import Rhino
root = os.path.dirname(__file__)
try:
    rs.GetPlugInObject("Grasshopper").RunHeadless()
    clr.AddReference("Grasshopper")
    import Grasshopper as G
    from Grasshopper.Kernel import GH_Document, GH_DocumentIO
    from Grasshopper.Kernel.Special import GH_NumberSlider
    from System.Drawing import PointF
    doc = GH_Document()
    doc.Enabled = False
    proxy = next(p for p in G.Instances.ComponentServer.ObjectProxies
                 if str(p.Desc.Name) == "GhPython Script" and not p.Obsolete)
    c = G.Instances.ComponentServer.EmitObject(proxy.Guid)
    def add(obj,x,y):
        obj.CreateAttributes()
        obj.Attributes.Pivot = PointF(x,y)
        doc.AddObject(obj,False)
    add(c,450,120)
    c.Code = open(os.path.join(root,"shell.py")).read()
    for i,(name,minimum,maximum,value) in enumerate([
        ("01 Form",1,6,1),("02 Height percent",50,130,100)]):
        slider = GH_NumberSlider()
        slider.NickName = name
        slider.Slider.DecimalPlaces = 0
        slider.Slider.Minimum = System.Decimal(minimum)
        slider.Slider.Maximum = System.Decimal(maximum)
        slider.SetSliderValue(System.Decimal(value))
        add(slider,50,100+80*i)
        c.Params.Input[i].AddSource(slider)
    doc.Enabled = True
    dest = os.path.join(root,"shell.gh")
    assert GH_DocumentIO(doc).SaveQuiet(dest)
    io = GH_DocumentIO()
    assert io.Open(dest) and io.Document.ObjectCount == 3
    model = Rhino.FileIO.File3dm()
    model.Settings.ModelUnitSystem = Rhino.UnitSystem.Millimeters
    assert model.Write(os.path.join(root,"blank.3dm"),7)
except:
    open(os.path.join(root,"error.txt"),"w").write(traceback.format_exc())
