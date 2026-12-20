"""Same Gauss points for each load pair; rank separately before aggregation."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from .durability import out,docs,cfg,tags
from .fatigue import steel,sn,metal,life
from .jobs import ROOT,sha


def inputs(level):
    d=out/level/'base'
    m=np.load(d/'split.npz')
    x,e,p,names=[m[k] for k in ('x','e','p','names')]
    ids=np.flatnonzero(p>=4)
    v=x[e[ids,:4]]
    w=.1381966011250105+np.eye(4)*.447213595499958
    xyz=np.einsum('ij,njk->nik',w,v)
    low=np.load(d/'solution.npz')['ip'][ids]
    return x,e,p,names,ids,xyz,low


def pair(level,tag,ids,low):
    d=out/level/tag
    if sha(d/'split.npz')!=sha(out/level/'base/split.npz'):
        with np.load(d/'split.npz') as a,np.load(out/level/'base/split.npz') as b:
            for key in ['x','e','p','names']:
                assert np.array_equal(a[key],b[key])
    high=np.load(d/'solution.npz')['ip'][ids]
    return metal(low,high)


def export(level='A'):
    import pyvista as pv
    docs.mkdir(parents=True,exist_ok=True)
    dest=out/'fields'
    dest.mkdir(exist_ok=True)
    x,e,p,names,ids,xyz,low=inputs(level)
    steel_ids=p[ids]
    bolts=pd.read_csv(out/level/'base/fasteners.csv')
    near=cKDTree(bolts[['x','y','z']].values).query(xyz)[0]
    grid=pv.UnstructuredGrid(np.c_[np.full(len(ids),10),e[ids]].ravel(),
                             np.full(len(ids),24,np.uint8),x)
    grid.cell_data['part']=steel_ids
    acc=np.zeros_like(near)
    rows=[]; trials=[]; contact=[]; records=[]; sensitivity=[]
    for tag in tags:
        directory=out/level/tag
        a=json.loads((directory/'info.json').read_text())
        assert a['floor']<1e-8 and a['residual_N']<.05 and a['moment_Nmm']<1
        records.append(dict(case_id=tag,**a))
        cp=pd.read_csv(directory/'contact.csv')

        disp=np.load(directory/'solution.npz')['u']
        u0=np.load(out/level/'base/solution.npz')['u']
        nn=cp[['nx','ny','nz']].values
        du=(disp-u0)[cp.I]-(disp-u0)[cp.J]
        cp['slide']=np.linalg.norm(du-((du*nn).sum(1))[:,None]*nn,axis=1)
        cp['force']=cp.area*cp.pressure
        for label,q in cp.groupby('label'):
            contact.append(dict(case=tag,label=label,peak_MPa=q.pressure.max(),
                max_gap_mm=max(0.,q.gap.max()),max_relative_tangent_mm=q.slide.max(),
                area_mm2=q.loc[q.pressure>0,'area'].sum(),normal_N=q.force.sum()))
        if tag=='base':continue
        boundary=pv.PolyData(x[cp.I.values])
        boundary['pressure_MPa']=cp.pressure.to_numpy()
        boundary['gap_mm']=cp.gap.clip(lower=0).to_numpy()
        boundary['relative_tangent_mm']=cp.slide.to_numpy()
        boundary.save(dest/(tag+'-interfaces.vtp'))
        fields=pair(level,tag,ids,low)
        g=fields['goodman']
        repeats=cfg['daily'].get(tag,0)*cfg['days']*cfg['years']
        acc+=repeats/fields['life']
        for j in range(4,len(names)):
            mask=steel_ids==j
            i,b=np.unravel_index(np.argmax(np.where(mask[:,None],g,-1)),g.shape)
            def peak(m):
                return g[m & mask[:,None]].max(initial=0)
            rows.append(dict(case=tag,part=names[j],element=ids[i]+1,ip=b+1,
                x=xyz[i,b,0],y=xyz[i,b,1],z=xyz[i,b,2],hole_center_distance_mm=near[i,b],
                near_hole_goodman=peak(near<=9),other_goodman=peak(near>9),
                p99_MPa=np.percentile(g[mask],99),**{k:v[i,b] for k,v in fields.items()}))
        for load,count in cfg['trials']:
            if (tag=='LC11' and load==500) or tag.endswith(str(load)):
                ref=steel['component']['nominal']*sn['amplitude_range'][0]
                trials.append(dict(case=tag,cycles=count,reference_only=tag.startswith('corner'),
                    max_amp_MPa=fields['amplitude'].max(),max_goodman_MPa=g.max(),
                    ref_factor=ref/g.max(),nominal_D=count/fields['life'].min(),
                    steel_static_margin=steel['yield']/fields['peak'].max(),
                    displacement_margin_mm=3-a['umax'],displacement_check='PASS' if a['umax']<=3 else 'FAIL',
                    fatigue='NOT EVALUATED'))
        peakidx=g.argmax(axis=1)
        for key,field in fields.items():
            grid.cell_data[key]=field[np.arange(len(g)),peakidx]
        grid.cell_data['factor_1e7']=steel['component']['nominal']*sn['amplitude_range'][0]/g.max(1)
        for count in [10000,50000,100000]:
            grid.cell_data[f'D_{count}']=count/grid.cell_data['life']
        grid.save(dest/(tag+'.vtu'))
    rank=[]
    for j in range(4,len(names)):
        mask=steel_ids==j
        i,b=np.unravel_index(np.argmax(np.where(mask[:,None],acc,-1)),acc.shape)
        rank.append(dict(part=names[j],element=ids[i]+1,ip=b+1,damage=acc[i,b],
                       x=xyz[i,b,0],y=xyz[i,b,1],z=xyz[i,b,2]))
    for k in steel['component']['sensitivity']:
        for stress in [.9,1.,1.1]:
            sensitivity.append(dict(retention=k,stress_scale=stress,
                damage=acc.max()*(stress*steel['component']['nominal']/k)**sn['exponent']))
    for file,values in [('steel',rows),('trials',trials),('contact',contact),
                        ('cases',records),('uncertainty',sensitivity)]:
        pd.DataFrame(values).to_csv(docs/(file+'.csv'),index=False)
    pd.DataFrame(rank).sort_values('damage',ascending=False).to_csv(docs/'ranking.csv',index=False)
    grid.clear_cell_data()
    grid.cell_data['part']=steel_ids
    grid.cell_data['Miner10y']=acc.max(1)
    grid.save(dest/'spectrum.vtu')
    assert pv.read(dest/'spectrum.vtu').n_cells==len(ids)
    i,b=np.unravel_index(acc.argmax(),acc.shape)
    print(rank,acc.max())
    hot=steel_ids==steel_ids[i]
    tag=max(
        [r for r in rows if r['part']==names[steel_ids[i]] and r['case'] in cfg['daily']],
        key=lambda r:cfg['daily'][r['case']]/r['life'])['case']
    fields=pair(level,tag,ids,low)
    fields['factor']=steel['component']['nominal']*sn['amplitude_range'][0]/fields['goodman']
    fields['damage']=acc
    fig,axes=plt.subplots(3,2,figsize=(8,10),layout='constrained')
    X,Y,Z=xyz[hot].reshape(-1,3).T
    for ax,k,label in zip(axes.flat,['mean','amplitude','goodman','life','factor','damage'],
              ['Mean principal [MPa]','Amplitude VM [MPa]','Goodman [MPa]','log10 cycles*','Factor at 1e7*','log10 D (10 y)*']):
        v=fields[k][hot].ravel()
        if k in ('life','damage'):v=np.log10(v.clip(1e-30))
        order=np.argsort(-v if k in ('life','factor') else v)
        sc=ax.scatter((X-.55*Y)[order],(Z+.28*Y)[order],c=v[order],s=3,
            vmax=np.percentile(v,95) if k in ('factor','life') else None,cmap='viridis_r' if k in ('life','factor') else 'inferno')
        ax.set_aspect('equal');ax.set_title(label);ax.axis('off')
        fig.colorbar(sc,ax=ax,shrink=.7)
    fig.suptitle(f'D425 / A / {names[steel_ids[i]]} / {tag}\nGauss points | * extrapolated screen | D uses full spectrum')
    fig.savefig(docs/'steel.png',dpi=190)
    plt.close(fig)


def convergence():
    rows=[]
    for level in ['A','B','C']:
        if not (out/level/'center1000/info.json').exists():continue
        x,e,p,names,ids,xyz,low=inputs(level)
        fields=pair(level,'center1000',ids,low)
        g=fields['goodman']
        if not rows:probe=xyz.reshape(-1,3)[g.argmax()]
        v=x[e[ids,:4]]
        vol=np.linalg.det(v[:,1:]-v[:,:1])/6
        mask=np.linalg.norm(xyz-probe,axis=2)<=6
        rows.append(dict(mesh=level,dof=x.size,peak_MPa=g.max(),p99_MPa=np.percentile(g,99),
             zone6mm_MPa=np.average(g[mask],weights=np.repeat(vol[:,None],4,axis=1)[mask]),
             zone_volume_mm3=(vol[:,None]*mask).sum()/4,damage_10k=1e4/fields['life'].min()))
    df=pd.DataFrame(rows)
    df.to_csv(docs/'convergence.csv',index=False)
    print(df.to_string(index=False))


if __name__=='__main__':
    export()
    convergence()
