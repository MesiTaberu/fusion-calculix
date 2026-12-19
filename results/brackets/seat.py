import sys,os,json,shutil,yaml
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from src import jobs,metrics
import pandas as pd
base=Path(__file__).resolve().parent
def solve(name):
    case,level=name.split('-')
    dest=base/'seat'/name
    shutil.copytree(base/'6-100'/'cad',dest/'cad',dirs_exist_ok=True)
    shutil.copytree(base/'6-100'/'config',dest/'config',dirs_exist_ok=True)
    f=dest/'config/loads.yaml'
    d=yaml.safe_load(f.read_text())
    xy={'center':[0,-225],'front':[0,-400],'left':[-260,-400],'right':[260,-400]}[case]
    d['cases']={'LC04':dict(F=[0,0,-784.8],xy=xy,diameter=100)}
    f.write_text(yaml.safe_dump(d))
    if level=='fine':
        f=dest/'config/mesh.yaml'
        d=yaml.safe_load(f.read_text())
        d['steel_mm']=5
        f.write_text(yaml.safe_dump(d))
    jobs.variant=metrics.variant=lambda v:dest
    ids=['LC04']
    b=jobs.prepare(name,level,'orthotropic',ids,{})
    rows=[]
    for c in ids:
        jobs.compute(b,level,'joint',c)
        folder=b/'results'/level/'joint'/c
        r=metrics.extract(b,level,name,folder)[0]
        assert len(pd.read_csv(folder/'fasteners.csv'))==48
        rows.append(dict(r,location=case,level=level,job=b.name))
        pd.DataFrame(rows).to_csv(dest/'summary.csv',index=False)
        print(name,c,r['max_norm'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        tasks=[pool.submit(solve,n) for n in ['right-fine','right-medium','front-medium','center-medium','left-medium']]
        for task in tasks:
            if task.exception():print(task.exception(),flush=True)
            task.result()
