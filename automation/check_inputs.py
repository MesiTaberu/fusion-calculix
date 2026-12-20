from pathlib import Path
import os,subprocess,sys,tempfile,json
from study import conditions,inspect_step
import yaml
here=Path(__file__).resolve().parent
root=here.parent

def test_family():
    for v,station,d in [('d425',[25,25,61],5),('d426',[22,22,57],6)]:
        p,h=inspect_step(Path('variants')/v/'cad/stand.step')
        assert h['diameter']==d and h['stations']==station and len(p)==12
        assert h['offsets']==[9,-9,0]

def test_invalid():
    valid=dict(mesh='A',material='orthotropic',preload_N=100,retained=[1,.3],permanent_N=100,diameter_mm=100,loads=['LC11'])
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/'conditions.yaml'
        for key,item in [('loads',['LC06']),('retained',[0]),('mesh','X'),('preload_N',-1),('extra',None),('loads',['../']),('permanent_N',float('nan'))]:
            f.write_text(yaml.safe_dump(dict(valid,**{key:item})))
            try:conditions(f)
            except ValueError:continue
            raise AssertionError(key)

def test_plan():
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)/'plan'
        folder=Path(t)/'studies/d426'
        folder.mkdir(parents=True)
        for name in ['model.step','conditions.yaml']:(folder/name).touch()
        for name in ['d426','../d426','missing','bad\njob']:
            r=subprocess.run([sys.executable,here/'plan.py'],cwd=t,env=dict(os.environ,NAME=name,GITHUB_OUTPUT=str(out),GITHUB_EVENT_NAME='workflow_dispatch'),capture_output=True)
            assert (r.returncode==0)==(name=='d426')
        assert json.loads(out.read_text().split('=',1)[1])==['d426']
