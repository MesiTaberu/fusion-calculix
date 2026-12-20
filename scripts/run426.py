from pathlib import Path
import sys,yaml,shutil
from scripts.diamond426 import cad
from src import d425_nl as nl,jobs,metrics
from src.durability import cfg
def run():
 v=Path('variants/d426').resolve()
 if not (v/'cad/stand.step').exists():
    cad(v/'cad',85,54,13,22,9,57,6,True,8.8,14)
    shutil.copytree('variants/d425/config',v/'config',dirs_exist_ok=True)
    for name in ['geometry','study']:
        p=v/'config'/f'{name}.yaml'
        y=yaml.safe_load(p.read_text())
        if name=='geometry':y['plate'].update(b=54,L=85,hole=6.6,sink=12,pilot=8.8,tip_R=13)
        else:
            y['cad_screws'].update(stations=[22,22,57])
            y['screw'].update(diameter=6,insert='E M6x13',machine_screw='M6x16')
        p.write_text(yaml.safe_dump(y,sort_keys=False))
 jobs.variant=metrics.variant=lambda name:v
 model=nl.setup('A')
 for pre in [100,30]:
    base=None
    for tag in ['base','front1000','LC11']:
        path=nl.solve(model,'A','D426'+tag,pre=pre,law='tension',seat=True,prev=base,durability=dict(cfg,tag=tag))
        if tag=='base':base=path
        dest=Path('docs/results/d426')/str(pre)/tag
        dest.mkdir(parents=True,exist_ok=True)
        for name in ['info.json','fasteners.csv','history.csv']:shutil.copyfile(path/name,dest/name)
if __name__=='__main__':run()
