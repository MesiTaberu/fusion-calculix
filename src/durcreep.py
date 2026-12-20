"""Quasi-static effective compliance and relaxation screen."""
import json
import sys
import numpy as np
import pandas as pd
import yaml
from .d425_nl import ROOT, CACHE, solve, prepare, build, cwd, sizes

cfg = yaml.safe_load((ROOT/'config/durcreep.yaml').read_text())
out = ROOT/'docs/results/durcreep'


def state(days, name):
    q = cfg['scenarios'][name]
    tau = np.asarray(cfg['tau_days'])
    f = lambda t: np.dot(cfg['weights'], -np.expm1(-t/tau))
    v = q['visco']*f(days)/f(3650)
    # Annual moisture reversal, cumulative absolute change in percentage points
    g = lambda t: -np.expm1(-4*q['delta_MC_pp']*t/(365*80))
    ms = q['ms']*g(days)/g(3650)
    shortening = q['shortening_10y']**(np.log1p(days/30)/np.log1p(3650/30))
    return 1/(1+v+ms), shortening


def equilibrium(E, pre, peak=False, prev=None):
    from .jobs import variant
    g = yaml.safe_load((variant('d425')/'config/loads.yaml').read_text())
    c = g['cases']['LC04']
    c['F'] = [0,0,-cfg['test_N']]
    parts = [{'F':[0,0,-cfg['permanent_N']]}] + ([c] if peak else [])
    h,s,d = sizes['A']
    b = prepare('d425','fine','orthotropic',['LC04'],dict(E=float(E),
        distribution=dict(radius=5.5),mesh_override=dict(fine=h,steel_mm=s,hole_mm=d),
        regions={'LC04':dict(parts=parts)}))
    with cwd(b):
        build('fine','LC04')
    return solve(b,'A','LC04_creep','LC04',float(pre)*cfg['preload_N'],'tension',prev,seat=True)


def calculate():
    runs = {}
    out.mkdir(parents=True,exist_ok=True)
    for name in ['initial','indoor','dry','humid']:
        E,pre = (1.,1.) if name=='initial' else state(3650,name)
        f = equilibrium(E,pre,prev=CACHE/'d425'/runs['initial'] if runs else None)
        runs[name] = f.name
        if name in ('initial','indoor'):
            inst = f if name=='initial' else equilibrium(1.,pre,prev=f)
            runs[name+'_elastic'] = inst.name
            runs[name+'_peak'] = equilibrium(1.,pre,True,inst).name
        (out/'jobs.json').write_text(json.dumps(runs,indent=2))
    runs['check365']=equilibrium(*state(365,'indoor'),prev=CACHE/'d425'/runs['initial']).name
    (out/'jobs.json').write_text(json.dumps(runs,indent=2))


if __name__ == '__main__' and '--solve' in sys.argv:
    calculate()

def summarize():
    from .fatigue import metal
    from .deck import skin
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import pyvista as pv
    runs = json.loads((out/'jobs.json').read_text())
    folders = {k:CACHE/'d425'/v for k,v in runs.items()}
    summaries = []
    states, axials = {}, {}
    for name,f in folders.items():
        a = json.loads((f/'info.json').read_text())
        a['run'] = name
        summaries.append(a)
        m = np.load(f/'split.npz')
        if name=='initial':
            x,e,p = m['x'],m['e'],m['p']
            top = np.unique(e[p==0])
            top = top[np.isclose(x[top,2],x[top,2].max(),rtol=0,atol=1e-5)]
        assert all(np.array_equal(m[k],v) for k,v in zip(['x','e','p'],[x,e,p]))
        states[name] = np.load(f/'solution.npz')['u']
        table = pd.read_csv(f/'fasteners.csv').set_index(['label','row'])
        axials[name] = table.axial
    summary = pd.DataFrame(summaries).set_index('run')
    summary.to_csv(out/'fem.csv')
    init = states['initial']
    rows, demand, traces = [], [], []
    fields = {}
    for scenario in cfg['scenarios']:
        ten = states[scenario]
        e10,r10 = state(3650,scenario)
        for day in cfg['days']:
            E,r = state(day,scenario)
            w = (1/E-1)/(1/e10-1)
            y = (1-r)/(1-r10)
            u = init+(ten-init)*w
            force = (axials['initial'] + y*(axials[scenario]-axials['initial'])).clip(lower=0)
            traces.append(force.rename("T_N").reset_index().assign(day=day,scenario=scenario))
            center = summary.loc['initial','center'] + w*(summary.loc[scenario,'center']-summary.loc['initial','center'])
            rows.append(dict(scenario=scenario,days=day,E_ratio=E,shortening_ratio=r,
                      max_top_z_mm=abs(u[top,2]).max(),center_down_mm=-center,
                      T_avg_N=force.mean(),T_min_N=force.min(),T_max_N=force.max(),
                      relative_sustained_stiffness=summary.loc['initial','center']/center,
                      method='FEM' if day in (0,3650) else 'response interpolation' if day<3650 else 'extrapolation'))
            if scenario=='indoor':
                fields[f'Uz_{day}d_mm']=u[:,2]
    history = pd.DataFrame(rows)
    history.to_csv(out/'history.csv',index=False)
    pd.concat(traces).to_csv(out/'fasteners.csv',index=False)
    for scenario in ('initial','indoor'):
        lo,hi = [scenario + k for k in ('_elastic','_peak')]
        l,h = [np.load(folders[z]/'solution.npz')['ip'][p>=4] for z in [lo,hi]]
        stress = metal(l,h)
        du = summary.loc[lo,'center']-summary.loc[hi,'center']
        demand.append(dict(state=scenario,delta_center_mm=du,K_N_mm=cfg['test_N']/du,
                           steel_alt_max_MPa=stress['amplitude'].max(),
                           goodman_max_MPa=stress['goodman'].max(),life_screen_cycles=stress['life'].min(),
                           T_range_N=(axials[hi]-axials[lo]).abs().max()))
    reloads = pd.DataFrame(demand)
    reloads.to_csv(out/'reload.csv',index=False)
    fig,axes=plt.subplots(4,1,figsize=(6,11),layout='constrained')
    for name,q in history.groupby('scenario'):
        for ax,key,label in zip(axes,['center_down_mm','relative_sustained_stiffness','T_avg_N'],
                  ['Center sag [mm]','Apparent stiffness / initial','Mean axial force [N]']):
            ax.plot(q.days+1,q[key],marker='o',label=name)
            ax.set_xscale('log')
            ax.set_ylabel(label)
            ax.grid(alpha=.2)
    axes[0].set_title('D425 / A / gravity + permanent uniform load')
    axes[0].legend()
    axes[2].set_xlabel('Day + 1')
    scatter=axes[3].scatter(x[top,0],x[top,1],c=(init-states['indoor'])[top,2],s=6,cmap='viridis')
    axes[3].set_aspect('equal')
    axes[3].set_title('Top / indoor / additional sag after 10 y [mm]')
    axes[3].set(xlabel='X [mm]',ylabel='Y [mm]')
    fig.colorbar(scatter,ax=axes[3])
    fig.savefig(out/'history.png',dpi=200)
    plt.close(fig)
    t,part=skin(e,p)
    tris=t[:,[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]].reshape(-1,3)
    ids,inv=np.unique(tris.ravel(),return_inverse=True)
    poly=pv.PolyData(x[ids],np.c_[np.full(len(tris),3),inv.reshape(-1,3)].ravel())
    poly.cell_data['part']=part.repeat(4)
    for key,v in fields.items():
        poly.point_data[key]=v[ids]
    poly.point_data['delta_10y_mm']=(states['indoor']-init)[ids]
    poly.save(out/'creep.vtp')
    assert pv.read(out/'creep.vtp').n_points==len(ids)


if __name__ == '__main__':
    summarize()
