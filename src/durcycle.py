"""Three consecutive cycles in one implicit CCX contact history."""
import os, sys, shutil, json
import numpy as np
import pandas as pd
from .durability import cfg, out, CACHE, vertical
from .native425 import surfaces, remap
from .solve import run


def cycles(mu=.3, inc=1., load='center1000'):
    master=out/'A/base'
    a=json.loads((master/'info.json').read_text())
    source=CACHE/'d425'/a['hash']
    f=out/f'cycle-{mu}-{inc}-{load}'
    f.mkdir(parents=True,exist_ok=True)
    for file in source.glob('*.inp'):
        shutil.copyfile(file,f/file.name)
    m=np.load(source/'split.npz')
    cp=pd.read_csv(source/'patches.csv')
    raw=remap(source,f,m,cp)
    if a['preload_setting']!=100: raise ValueError("Native benchmark assumes 100N")
    (f/'contacts.inp').write_text(surfaces(m,cp,'SURFACE TO SURFACE',20.,mu))
    ids=np.flatnonzero(m['p']>=4)+1
    with (f/'mesh.inp').open('a') as file:
        file.write('*ELSET,ELSET=METALS\n')
        for i in range(0,len(ids),12):file.write(','.join(map(str,ids[i:i+12]))+'\n')
    steps=''
    for j,tag in enumerate([None,'base']+[load,'base']*3):
        steps+=f'*STEP,INC=64\n*STATIC\n{inc},1.,0.0001,{inc}\n'
        if j==1:steps+='*DLOAD\nALLE,GRAV,9810.,0.,0.,-1.\n'
        steps+='*CLOAD,OP=NEW'+raw
        if tag:
            F=vertical(m,dict(cfg,tag=tag))
            steps+=''.join(f'{i+1},3,{F[i,2]:.12g}\n' for i in np.flatnonzero(F[:,2]))
        steps+='*EL PRINT,ELSET=METALS,GLOBAL=YES,FREQUENCY=1000\nS\n*NODE PRINT,NSET=FLOOR,TOTALS=ONLY\nRF\n*NODE FILE,NSET=ALLN,FREQUENCY=1000\nU\n*CONTACT FILE,FREQUENCY=1000\nCDIS,CSTR\n*END STEP\n'
    (f/'loadcases.inp').write_text(steps)
    os.environ.setdefault('CCX_TIMEOUT','5400')
    run(f)
    a=np.loadtxt(f/'main.sta',skiprows=2,ndmin=2)
    assert a[-1,0]==8 and abs(a[-1,4]-8)<1e-6

if __name__=='__main__':
    cycles(*map(float,sys.argv[1:]))
