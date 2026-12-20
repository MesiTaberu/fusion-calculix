import json,shutil,sys
from pathlib import Path
from src import accelerated426 as nl
from src.durability import cfg
id=sys.argv[1]
root=Path('docs/results/d426')/(id+'aged')
data=json.loads((root/'base/info.json').read_text())
prev=nl.CACHE/'d425'/data['hash']
path=nl.solve(nl.CACHE/'jobs'/data['job'],'A',id+'agedLC11',pre=data['preload_setting'],law='tension',seat=True,prev=prev,durability=dict(cfg,tag='LC11',clamp=None))
dest=root/'LC11'
dest.mkdir(parents=True,exist_ok=True)
for name in ['info.json','fasteners.csv','history.csv']:shutil.copyfile(path/name,dest/name)
