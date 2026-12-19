"""Match actual displacements at both sides of every nominal flat contact."""
from src.d425_nl import CACHE,dest,library,center
import json,re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def blocks(f,x):
 with f.open() as stream:
    for line in stream:
        if not line.startswith(' -4  DISP'):continue
        u=np.full_like(x,np.nan)
        for row in stream:
            if row.startswith(' -3'):break
            if row.startswith(' -1'):
                u[int(row[3:13])-1]=[float(row[k:k+12]) for k in (13,25,37)]
        yield u

def evaluate(method,base):
 folder=CACHE/'native425'/method
 linear=method.endswith('c4')
 m=np.load(base/'split.npz')
 x,e,p=(m[k] for k in ['x','e','p'])
 cp=pd.read_csv(base/'patches.csv')
 n=cp[['nx','ny','nz']].values
 face=x[e[:,:4]]
 volume=np.linalg.det(face[:,1:]-face[:,:1])/6
 lib=library()
 w=9810*volume*np.array([lib[k]['rho']['value'] for k in ['Oak']+['Rubber']*3+['Steel']*8])[p]
 onfloor=x[e,2]<150.0001
 share=np.array(([.25]*4+[0]*6) if linear else [-.05]*4+[.2]*6)
 floor_weight=w@(onfloor@share)
 dat=(folder/'main.dat').read_text()
 total=re.findall(r'total force .*?time\s+\S+\s+([\d.\-+ E]+)',dat)
 assert len(total)==5
 for k,(u,reaction) in enumerate(zip(blocks(folder/'main.frd',x),total,strict=True)):
    g=((u[cp.I]-u[cp.J])*n).sum(1)
    if linear:
        mids,indices=np.unique(e[:,4:].ravel(),return_index=True)
        endpoints=e[:,[(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]].reshape(-1,2)[indices]
        u[mids]=u[endpoints].mean(1)
    assert np.isfinite(u).all()
    rf=np.fromstring(reaction,sep=' ')
    err=rf[2]-((w.sum()-floor_weight) if k>=2 else 0)-(1000 if k==3 else 0)
    yield dict(model=method,step=k+1,center_z=center(x,e[p==0],u),U=np.linalg.norm(u,axis=1).max(),overlap=max(0,-np.nanmin(g)),opening=np.nanmax(g),force_error_N=err,floor_gravity_N=floor_weight,RFz=rf[2])

def report():
 base=CACHE/'d425'/json.loads((dest/'A_tighten_info.json').read_text())['hash']
 rows=[]
 for log in sorted(dest.glob('native_*.txt')):
    method=log.stem[7:]
    rows.extend(evaluate(method,base))
 df=pd.DataFrame(rows)
 df.to_csv(dest/'native.csv',index=False)
 print(df[df.step==4].round(6).to_string(index=False))
 fig,ax=plt.subplots(1,2,figsize=(10,4),layout='constrained')
 for method,g in df.groupby('model'):
    if method not in ['mortarc4','penaltyc4','mortar3d','penalty3d','penalty']:continue
    for a,field in zip(ax,['center_z','overlap']):
        a.plot(g.step,g[field],marker='o',label=method)
 for a in ax:
    a.set_xticks([1,2,3,4,5],['Clamp','Hold','Gravity','Load','Unload'])
    a.grid(alpha=.2)
 ax[0].set_title('Top center Uz [mm]')
 ax[1].set_title('Maximum nodal overlap [mm]')
 ax[0].legend(fontsize=8)
 fig.savefig(dest/'native.png',dpi=160)
 plt.close(fig)
if __name__=='__main__':report()
