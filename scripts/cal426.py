from src import calibrated426 as nl,jobs,metrics
from src.durability import cfg
import pandas as pd
from pathlib import Path
import shutil,sys,json
def run(id):
 v=Path('variants'/Path(id)).resolve()
 if id=='d426': jobs.variant=metrics.variant=lambda name:v
 model=nl.setup('A')
 directory=Path('docs/results/d426')
 basefile=directory/'100/base' if id=='d426' else Path('.femcache/durability/A/base')
 init=pd.read_csv(basefile/'fasteners.csv').axial.mean()
 base=None
 pre=30.
 for tag in ['base','front1000']:
    target=init*.3 if tag=='base' else None
    path=nl.solve(model,'A',id+'aged'+tag,pre=pre,law='tension',seat=True,prev=base,durability=dict(cfg,tag=tag,clamp=target))
    if tag=='base':
        base=path
        pre=json.loads((path/'info.json').read_text())['preload_setting']
    dest=directory/(id+'aged')/tag
    dest.mkdir(parents=True,exist_ok=True)
    for name in ['info.json','fasteners.csv','history.csv']:shutil.copyfile(path/name,dest/name)
if __name__=='__main__':
 import subprocess
 run(sys.argv[1])
 subprocess.run([sys.executable,'-m','scripts.finish426',sys.argv[1]],check=True)
