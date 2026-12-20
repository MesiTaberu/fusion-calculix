"""Vertical service histories on the split D425 model."""
import sys, json, shutil, re, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import yaml
from .d425_nl import ROOT,CACHE,setup,solve
from .deck import skin,patch
from .jobs import sha

cfg=yaml.safe_load((ROOT/'config/durability.yaml').read_text())
out=CACHE/'durability'
docs=ROOT/'docs/results/durability'
tags=['base','center1000','front500','LC11','corner1000']+[k+str(n) for k in
      ['center','front','offset','uniform','combined','corner'] for n in [300,500,1000]
      if k+str(n) not in ['center1000','front500','corner1000']]

def vertical(m,params):
    tag=params['tag']
    x,e,p=m['x'],m['e'],m['p']
    tri,part=skin(e,p)
    t=tri[(part==0)&(x[tri,2].min(1)>x[:,2].max()-1e-4)]
    lo,hi=x[t].min((0,1)),x[t].max((0,1))
    mid=(lo+hi)/2
    front=lo[1]+params['diameter']/2
    w,_=patch(x,t,{})
    extra=params['permanent_N']
    point=0
    if tag!='base':
        if tag=='LC11':kind,n='combined',900
        else:
            kind,num=re.fullmatch('([a-z]+)([0-9]+)',tag).groups()
            n=int(num)
        portion={'uniform':1,'combined':params['combined_uniform']}.get(kind,0.)
        extra+=n*portion
        point=n*(1-portion)
    F=np.zeros_like(x)
    F[:,2]=-extra*w
    if point:
        xy=dict(center=mid[:2],front=[mid[0],front],combined=[mid[0],front],
                offset=[mid[0]+params['offset_fraction']*(hi[0]-mid[0]),mid[1]],
                corner=[hi[0]-params["corner_inset_flat_mm"],front])[kind]
        q,_=patch(x,t,dict(xy=xy,diameter=params['diameter']))
        F[:,2]-=point*q
    assert abs(F[:,2].sum()+extra+point)<1e-6
    return F

def one(task):
    b,level,tag,prev=task
    case=solve(b,level,'LC04_'+tag,pre=cfg['preload_N'],law='tension',seat=True,
               prev=prev,durability=dict(cfg,tag=tag))
    d=out/level/tag
    d.mkdir(parents=True,exist_ok=True)
    for name in ['split.npz','solution.npz','fasteners.csv','contact.csv','orientations.inp','history.csv','info.json']:
        shutil.copyfile(case/name,d/name)
    return case

def run(level,selected):
    b=setup(level)
    baseline=one((b,level,'base',None))
    tasks=[(b,level,k,baseline) for k in selected if k!='base']
    workers=int(os.getenv('DUR_WORKERS','1'))
    if workers>1:
        with ProcessPoolExecutor(workers) as pool:list(pool.map(one,tasks))
    else:
        for task in tasks:one(task)

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2:] or tags)
