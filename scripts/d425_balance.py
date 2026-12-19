"""Subassembly free bodies using signed connector forces and tributary pressures."""
import json
import numpy as np
import pandas as pd
from src.d425_nl import CACHE, dest, library


def body(tag):
    a = json.loads((dest/(tag+'_info.json')).read_text())
    f = CACHE/'d425'/a['hash']
    m = np.load(f/'split.npz')
    x,e,p,names = [m[k] for k in ('x','e','p','names')]
    u = np.load(f/'solution.npz')['u']
    v = x[e[:,:4]]
    lib = library()
    weights = 9810*np.linalg.det(v[:,1:]-v[:,:1])/6
    weights *= np.array([lib[t]['rho']['value'] for t in ['Oak']+['Rubber']*3+['Steel']*8])[p]
    owner = np.full(len(x),-1)
    owner[e] = p[:,None]
    rows = []

    def add(part, source, xyz, force):
        rows.append([tag,part,source,*force.sum(0),*np.cross(xyz,force).sum(0)])

    for i,part in enumerate(names):
        w = weights[p==i]
        add(part,'gravity',v[p==i].mean(1),np.outer(w,[0,0,-1]))
    source = CACHE/'jobs'/a['job']/'results/fine/joint'/a['case']/'loadcases.inp'
    loads = source.read_text().split('*CLOAD,OP=NEW')[1].split('*INCLUDE')[0]
    F = np.zeros_like(x)
    for row in loads.strip().splitlines():
        n,d,val = row.split(',')
        F[int(n)-1,int(d)-1] += float(val)
    assert np.all(owner[np.linalg.norm(F,axis=1)>0]==0)
    add(names[0],'external',x,F)
    cp = pd.read_csv(f/'contact.csv')
    for label,g in cp.groupby('label'):
        normal = g[['nx','ny','nz']].values
        force = (g.pressure*g.area).values[:,None]*normal
        for sign,col in [(1,'I'),(-1,'J')]:
            ids = g[col].values
            assert len(set(owner[ids])) == 1
            add(names[owner[ids[0]]],label,x[ids],sign*force)
    slots = pd.read_csv(dest/(tag+'_fasteners.csv'))
    refs = json.loads((f/'weights.json').read_text())
    for i,s in enumerate(slots.itertuples()):
        first,second = refs[2*i:2*i+2]
        du = first[1]@u[first[0]]-second[1]@u[second[0]]
        axis = np.array([s.nx,s.ny,s.nz])
        force = s.axial*axis+s.kt*(du-du@axis*axis)
        for sign,(ids,w) in [(-1,first),(1,second)]:
            assert len(set(owner[ids])) == 1
            add(names[owner[ids[0]]],s.label+'_'+str(s.row),x[ids],sign*np.outer(w,force))
    return pd.DataFrame(rows,columns='tag body source Fx Fy Fz Mx My Mz'.split())


def main():
    frames = [body(tag) for tag in ['D_LC04','A_LC11','A_LC05_slack','A_LC05_cap']
              if (dest/(tag+'_info.json')).exists()]
    data = pd.concat(frames)
    sums = data.groupby(['tag','body']).sum(numeric_only=True)
    free = sums.drop(index='Bottom',level=1)
    print(free.abs().max())
    print(sums.xs('Bottom',level=1).round(3))
    assert free.iloc[:,:3].abs().max().max()<.05
    assert free.iloc[:,3:].abs().max().max()<50
    data.to_csv(dest/'paths.csv',index=False)
    sums.to_csv(dest/'bodies.csv')

if __name__=='__main__':
    main()
