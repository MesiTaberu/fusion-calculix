"""D425 insert screening, all loads in N, displacements mm, pressure MPa."""
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import root
from src import thread_vv as th, wood_bearing_vv as wb

BASE = Path("docs/results")
OUT = BASE / "insert425_vv"


def coupled(T, V, angle, n=64, mu=.25, depth=18., limit=6., E=1., gap=0.,
            radial_gap=0., h=5., strength=1., slope=.05, **shape):
    """Rigid insert, no rotation. Normal flank + capped tangential force + radial core."""
    triangles = th.flank(n, **shape)
    a = -np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])/2
    area = np.linalg.norm(a,axis=1)
    N = a/area[:,None]
    x,y,z = N.T
    q = np.c_[x*x,y*y,z*z,x*y,x*z,y*z]
    data = th.library()['Rubber']
    S = th.compliance([data[k]['value'] for k in th.ORDER])
    k = E/depth/np.sum((q@S)*q,axis=1)
    phi = np.arange(2*n)*np.pi/n
    R = np.c_[np.cos(phi),np.sin(phi),0*phi]
    kr = E*wb.modulus(phi)/h
    Y = strength/(R[:,0]**2/32 + R[:,1]**2/4.7)
    A = shape.get('pilot',7.8)/2*13*np.pi/n
    load = np.array([V*np.cos(angle), V*np.sin(angle), T])

    def residual(u,detail=False):
        d = N@u
        pen = np.maximum(d-gap,0)
        trial = k*pen
        p = limit*np.tanh(trial/limit)+.03*np.maximum(trial-limit,0)
        slip = u-N*d[:,None]
        tau = np.minimum(.4*k*pen/np.maximum(d,1e-15),
                         mu*p/np.maximum(np.linalg.norm(slip,axis=1),1e-15))
        flank = (area*p)@N+(area*tau)@slip
        pr = kr*np.maximum(R@u-radial_gap,0)
        pr = np.minimum(pr,Y+slope*(pr-Y))
        error = flank+A*pr@R-load
        if detail:
            return dict(uz=u[2], ur=np.linalg.norm(u[:2]), flank_MPa=p.max(),
                        core_MPa=pr.max(), residual_N=np.linalg.norm(error),
                        flank_shear_N=flank[:2]@load[:2]/V)
        return error
    u0 = load/[50000,50000,7300] + [0,0,gap*1.1]
    u0[np.abs(u0)<1e-13]=0.0
    sol = root(residual,u0)
    if np.linalg.norm(sol.fun)>1e-6:
        sol = root(residual,u0+[0,0,.01],method='lm')
    result = residual(sol.x,True)
    if not result['residual_N']<1e-6:
        raise ArithmeticError(result)
    return result


def main():
    OUT.mkdir(exist_ok=True)
    th.library = wb.library = lru_cache()(th.library)
    axial = pd.read_csv(BASE/'thread_vv/lhs.csv').drop(columns='u187_mm')
    radial = pd.read_csv(BASE/'wood_vv/lhs.csv').iloc[:,:6]
    rng = np.random.default_rng(425)
    samples = radial.iloc[rng.choice(len(radial),len(axial),replace=False)]
    records, checks, joint = [], [], []
    for case in ['D_LC04','A_LC05_slack','A_LC05_cap']:
        df = pd.read_csv(BASE/'d425'/f'{case}_fasteners.csv')
        assert len(df)==48 and not df.duplicated(['label','row']).any()
        for oak in (False,True):
            sub = df[df.label.str.endswith('_Oak')==oak]
            material = 'Oak' if oak else 'Rubber'
            tension = sub.axial.clip(lower=0)
            def invert(options):
                f = th.curve(wood=material,**options)[0]
                assert f.max()>=tension.max()
                return np.where(tension>0,np.interp(tension,f,th.U),0.)
            u = np.stack([invert(o) for o in axial.to_dict('records')])
            sub = sub[['label','row','axial','shear']].copy()
            sub['case'] = case
            sub['pull_mm'] = invert({})
            for col,v in zip(['p05','p50','p95'],np.quantile(u,[.05,.5,.95],axis=0)):
                sub['pull_'+col+'_mm'] = v
            records.append(sub)
        for name in ['axial','shear']:
            item = df.loc[df[name].idxmax()]
            assert not item.label.endswith('_Oak')
            T,V = item.axial,item.shear
            meta = dict(case=case,peak=name,label=item.label,row=item.row,T=T,V=V)
            for deg in [0,90,180,270]:
                for n in [32,64,128]:
                    checks.append(dict(**meta,deg=deg,n=n,**coupled(T,V,np.radians(deg),n)))
            radial_only = wb.solve(V,**{col: radial[col].values for col in radial})['mm']
            for i,(a,(_,b)) in enumerate(zip(axial.to_dict('records'),samples.iterrows())):
                joint.append(dict(**meta,i=i,radial_id=b.name,
                    **coupled(T,V,b.angle,radial_gap=b.gap,h=b.h,strength=b.strength,
                              slope=b.slope,**a)))
            print(case,name,np.quantile(radial_only,[.05,.5,.95]))
    pd.concat(records).to_csv(OUT/'forces.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'mesh.csv',index=False)
    d = pd.DataFrame(joint)
    d.to_csv(OUT/'joint.csv',index=False)
    table = d.groupby(['case','peak'])[['uz','ur','flank_MPa','core_MPa']].quantile([.05,.5,.95])
    print(table, d.residual_N.max())
    table.to_csv(OUT/'quantiles.csv')
    plot(d)


def plot(d):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,2,figsize=(7,10),layout='constrained',sharex=True,sharey=True)
    for ((case,peak),group),ax in zip(d.groupby(['case','peak']),axes.flat):
        points=ax.scatter(group.ur,group.uz,c=group.flank_MPa,s=9,vmin=0,vmax=3,cmap='viridis')
        ax.set_title(f'{case} / max {peak}',fontsize=10)
    fig.supxlabel('Transverse translation [mm]')
    fig.supylabel('Axial translation [mm]')
    fig.colorbar(points,ax=axes,label='Peak flank pressure [MPa]',extend='max')
    fig.savefig(OUT/'joint.png',dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
