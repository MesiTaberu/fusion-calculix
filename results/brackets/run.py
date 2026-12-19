import sys,os,json,shutil,yaml
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from src import jobs,metrics
import pandas as pd
base=Path(__file__).resolve().parent
def solve(name):
    t,L=name.split('-');t=float(t);L=int(L)
    dest=base/name
    dest.mkdir(exist_ok=True)
    source=root/'variants/v03'
    if L==35:shutil.copytree(source/'cad',dest/'cad',dirs_exist_ok=True)
    shutil.copytree(source/'config',dest/'config',dirs_exist_ok=True)
    for k in ['geometry','mesh','study']:
        f=dest/'config'/(k+'.yaml')
        d=yaml.safe_load(f.read_text())
        if k=='geometry':d['plate'].update(t=t,L=L)
        if k=='mesh':d['steel_mm']=8
        if k=='study' and L!=35:d['cad_screws']['stations']=[12,L/2,L-12]
        f.write_text(yaml.safe_dump(d,sort_keys=False))
    jobs.variant=metrics.variant=lambda v:dest
    level='medium'
    ids=['LC06','LC08','LC05']
    b=jobs.prepare(name,level,'orthotropic',ids,{})
    rows=[]
    for c in ids:
        jobs.compute(b,level,'joint',c)
        folder=b/'results'/level/'joint'/c
        r=metrics.extract(b,level,name,folder)[0]
        assert len(pd.read_csv(folder/'fasteners.csv'))==48
        rows.append(dict(r,t=t,L=L,job=b.name))
        pd.DataFrame(rows).to_csv(dest/'summary.csv',index=False)
        print(name,c,r['max_norm'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        tasks=[pool.submit(solve,n) for n in ['6-150','4.5-150','6-100','4.5-100','3-35','6-70','4.5-70']]
        for task in tasks:
            if task.exception():print(task.exception(),flush=True)
            task.result()
