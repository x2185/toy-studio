"""Use an isolated Windows Rhino instance for the all-parts 3DM packing workflow."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from carton_report import report

RUN = """import os, traceback, json
root=os.path.dirname(__file__)
try:
    for name in ('carton.py','carton_rhino.py'):
        path=os.path.join(root,name)
        exec(compile(open(path,'rb').read(),path,'exec'))
    job=json.load(open(os.path.join(root,'job.json')))
    packing_file(os.path.join(root,'sample.3dm'),job,os.path.join(root,'result'))
except:
    open(os.path.join(root,'error.txt'),'w').write(traceback.format_exc())
"""


def main():
    p=argparse.ArgumentParser()
    for key in ('rhino','model','job','output'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    if a.output.exists() or a.rhino.name.lower()!='rhino.exe' or a.model.suffix.lower()!='.3dm':
        raise ValueError("Use Rhino.exe, a trusted standalone 3dm and a new output directory")
    job=json.loads(a.job.read_text(encoding='utf-8-sig'))
    with tempfile.TemporaryDirectory(prefix='carton-') as d:
        root=Path(d)
        for name in ('carton.py','carton_rhino.py'):
            shutil.copyfile(Path(__file__).with_name(name),root/name)
        shutil.copyfile(a.model,root/'sample.3dm')
        (root/'job.json').write_text(json.dumps(job),encoding='ascii')
        script=root/'run.py'
        script.write_text(RUN,encoding='ascii')
        cmd=f'"{a.rhino.resolve()}" /nosplash /notemplate /runscript="-_RunPythonScript ""{script}"" _-Exit"'
        opts=subprocess.STARTUPINFO()
        opts.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        opts.wShowWindow=subprocess.SW_HIDE
        subprocess.run(cmd,check=True,timeout=360,startupinfo=opts)
        if (root/'error.txt').exists():
            raise RuntimeError((root/'error.txt').read_text(errors='replace'))
        result=root/'result'
        data=json.loads((result/'packing.json').read_text())
        if data['readback_pairs']!=job['count']*(job['count']-1)//2:
            raise ValueError("Placement verification incomplete")
        report(data,result/'packing.html')
        shutil.copytree(result,a.output)


if __name__=='__main__':
    main()
