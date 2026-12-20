import json,os,re,subprocess
from pathlib import Path
if os.environ['GITHUB_EVENT_NAME']=='push':
    raw=subprocess.check_output(['git','diff','--name-only','-z',os.environ['BEFORE'],'HEAD','--','studies/']).decode()
    names=sorted({p.split('/')[1] for p in raw.split('\0') if p and Path(*p.split('/')[:2]).exists()})
else:names=[os.environ['NAME']]
for n in names:
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,49}',n):raise ValueError('Invalid study name')
    for file in ['model.step','conditions.yaml']:
        p=Path('studies')/n/file
        if not p.is_file() or p.is_symlink(): raise ValueError(f'Missing or linked input: {p}')
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('names='+json.dumps(names),file=f)
