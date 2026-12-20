"""Native face-contact endpoint histories. No assumption of measured slip work."""
import json, re
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .durability import docs, out
from .fatigue import metal,rainflow,life
from .post import vm,dat
from .vv import center


def blocks(path):
    with path.open() as stream:
        for line in stream:
            if not line.startswith(' -4'):continue
            name=line.split()[1]
            if name not in ('DISP','CONTACT'): continue
            size={'DISP':3,'CONTACT':6}[name]
            lines=[]
            for l in stream:
                if l.startswith(' -3'):break
                if l.startswith(' -1'):lines.append(l[:13+size*12].rstrip('\n'))
            a=np.asarray(lines,dtype='S'+str(13+size*12))
            rec=a.view([('key','S3'),('node','S10'),('val','S12',(size,))])
            yield name,rec['node'].astype(int)-1,rec['val'].astype(float)


def series(f):
    m=np.load(out/'A/base/split.npz')
    x,e,p=m['x'],m['e'],m['p']
    cp=pd.read_csv(out/'A/base/contact.csv')
    n=cp[['nx','ny','nz']].values
    frames=list(dat(f/'main.dat'))
    ids=np.flatnonzero(p>=4)
    assert len(frames)==8
    for r in frames:
        assert np.array_equal(r[:,0],np.repeat(ids+1,4))
        assert np.array_equal(r[:,1],np.tile([1,2,3,4],len(ids)))
    s=np.array([r[:,2:] for r in frames])
    pairs=[metal(s[j-1],s[j]) for j in [2,4,6]]
    idx=pairs[-1]['goodman'].argmax()
    hist=s[:,idx]
    # Project on the last range in the deviatoric VM inner product.
    axis=hist[6]-hist[5]
    axis[:3]-=axis[:3].mean()
    proj=hist@(axis*np.array([1.5]*3+[3.]*3))/vm(axis)
    cycles=rainflow(proj[1:])
    rf=pd.DataFrame(cycles,columns=['range_MPa','mean_projected_MPa','weight'])
    rf['D_projected']=rf.weight/life(.5*rf.range_MPa/(1-rf.mean_projected_MPa.clip(lower=0)/400))
    rf.to_csv(docs/(f.name+'-rainflow.csv'),index=False)
    mu=float(f.name.split('-')[1])
    rec=[]
    for name,nodes,values in blocks(f/'main.frd'):
        if name=='DISP':
            u=np.zeros_like(x)
            u[nodes]=values
            continue
        j=len(rec)
        contact=np.zeros((len(x),6))
        assert not values[nodes>=len(x)].any()
        contact[nodes[nodes<len(x)]]=values[nodes<len(x)]
        delta=u[cp.I]-u[cp.J]
        gap=(delta*n).sum(1)
        tan=delta-gap[:,None]*n
        press=np.maximum(contact[cp.I,3],0.)
        record=dict(model=f.name,step=j+1,center_z=center(x,e[p==0],u),
            max_gap=max(0.,gap.max()),pressure_MPa=contact[:,3].max(),
            relative_tangent_mm=np.linalg.norm(tan,axis=1).max(),
            cslip_mm=np.linalg.norm(contact[:,1:3],axis=1).max(),
            coulomb_path_proxy_Nmm=0 if j==0 else mu*np.sum(cp.area.values*.5*(press+lastP)*np.linalg.norm(tan-lastT,axis=1)),
            element=int(frames[0][idx,0]),ip=int(frames[0][idx,1]),
            vm_here=vm(hist[j]),signed_projection=proj[j],**dict(zip(['xx','yy','zz','xy','xz','yz'],hist[j])))
        if j in [2,4,6]:
            a=pairs[j//2-1]
            record.update(hot_goodman=a['goodman'][idx],hot_alt=a['amplitude'][idx],
                          hot_mean=a['mean'][idx],peak_goodman=a['goodman'].max())
        lastP,lastT=press,tan
        rec.append(record)
    assert len(rec)==8
    return rec


def main():
    docs.mkdir(exist_ok=True,parents=True)
    rows=[]
    for f in sorted(out.glob('cycle-*')):
        if (f/'done.json').exists() and (f/'main.sta').read_text().splitlines()[-1].split()[0]=='8':
            rows+=series(f)
    df=pd.DataFrame(rows)
    df.to_csv(docs/'cycles.csv',index=False)
    fig,axs=plt.subplots(4,1,figsize=(6,10),layout='constrained')
    for name,t in df.groupby('model'):
        for ax,k,label in zip(axs,['center_z','peak_goodman','pressure_MPa','cslip_mm'],
            ['Center Uz [mm]','Goodman peak [MPa]','Contact pressure [MPa]','CCX tangential displacement [mm]']):
            q=t.dropna(subset=[k])
            ax.plot(q.step,q[k],'o-',label=name)
            ax.set_ylabel(label);ax.grid(alpha=.25)
        print(name,t.peak_goodman.dropna().values,t.center_z.values,t.coulomb_path_proxy_Nmm.sum())
    axs[0].legend(fontsize=8)
    axs[-1].set_xticks(range(1,9),['Clamp','Hold','P1','U1','P2','U2','P3','U3'])
    fig.savefig(docs/'cycles.png',dpi=180)
    plt.close(fig)
if __name__=='__main__':main()
