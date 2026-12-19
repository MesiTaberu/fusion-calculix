"""Native CCX face contact comparison, tangent frozen at seating."""
from .d425_nl import CACHE,ROOT,dest,sha,key
from .solve import run
from .deck import faces
import numpy as np,pandas as pd,json,shutil,sys

def surfaces(m,cp,method,K=20.,mu=.3,reverse=False):
 e=m['e']
 tri=e[:,faces].reshape(-1,6)
 lines=['*SURFACE INTERACTION,NAME=INT','*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR',str(K)]
 if mu:lines += ["*FRICTION",f"{mu},{K/2}"]
 for j,(_,g) in enumerate(cp.groupby('label')):
    for side in ['I','J']:
        ids=np.flatnonzero(np.isin(tri,g[side].to_numpy()).all(1))
        assert len(ids)
        lines+=['*SURFACE,NAME='+side+str(j)]+[f'{k//4+1},S{k%4+1}' for k in ids]
    lines+=['*CONTACT PAIR,INTERACTION=INT,TYPE='+method,f'J{j},I{j}' if reverse else f'I{j},J{j}']
 return '\n'.join(lines)+'\n'

def remap(source,f,m,cp):
 from .distribution import equation
 x,e,p,names=(m[k] for k in ('x','e','p','names'))
 con=(f/'connections.inp').read_text().split('*EQUATION')[0]
 slots=pd.read_csv(source/'slots.csv')
 excluded=np.union1d(cp.I,cp.J)
 indices={a:np.setdiff1d(np.unique(e[p==j,:4] if f.name.endswith('c4') else e[p==j]),excluded) for j,a in enumerate(names)}
 eq=[]
 weights=[]
 F=np.zeros_like(x)
 for slot in slots.itertuples():
    target=np.array([slot.x,slot.y,slot.z])
    for side,part in enumerate(slot.label.split('_')):
        ids=indices[part]
        ids=ids[np.argsort(np.linalg.norm(x[ids]-target,axis=1))[:48]]
        A=np.c_[np.ones(len(ids)),(x[ids]-target)/5]
        w=np.linalg.pinv(A)[0]
        assert max(abs(w@x[ids]-target))<1.e-6 and abs(w.sum()-1)<1.e-7
        equation(eq,[slot.I,slot.J][side],ids,w)
        F[ids]+=np.outer(w,[slot.nx,slot.ny,slot.nz])*(100 if side else -100)
        weights.append((ids.tolist(),w.tolist()))
 (f/'connections.inp').write_text(con+'\n'.join(eq)+'\n')
 (f/'weights.json').write_text(json.dumps(weights))
 return '\n'+''.join(f'{i+1},{k+1},{F[i,k]:.12g}\n' for i,k in zip(*np.nonzero(F)))

def native(method):
 info=json.loads((dest/'A_tighten_info.json').read_text())
 source=CACHE/'d425'/info['hash']
 f=CACHE/'native425'/method
 f.mkdir(parents=True,exist_ok=True)
 for s in source.glob('*.inp'):shutil.copyfile(s,f/s.name)
 m=np.load(source/'split.npz')
 x=m['x']
 cp=pd.read_csv(source/'patches.csv')
 form='MORTAR' if method.startswith('mortar') else 'SURFACE TO SURFACE'
 (f/'contacts.inp').write_text(surfaces(m,cp,form,5000. if 'hard' in method else 20.,0. if 'dry0' in method else .3,'reverse' in method))
 raw=(source/'loadcases.inp').read_text().split('*CLOAD,OP=NEW')[1].split('*INCLUDE')[0]
 if method.endswith(('3d','c4')):raw=remap(source,f,m,cp)
 loads=(CACHE/'jobs'/info['job']/'results/fine/joint/LC04/loadcases.inp').read_text().split('*CLOAD,OP=NEW')[1].split('*INCLUDE')[0]
 if method.endswith('c4'):
    # Retain element and corner IDs. Redistribute each midside load to its two vertices.
    elements=m['e']
    corners=np.unique(elements[:,:4])
    mesh=(f/'mesh.inp').read_text()
    refs=mesh.split('*NODE\n')[-1]
    lines=['*NODE,NSET=ALLN']+[f'{i+1},{x[i,0]:.10g},{x[i,1]:.10g},{x[i,2]:.10g}' for i in corners]
    for i,part in enumerate(m['names']):
        lines+=['*ELEMENT,TYPE=C3D4,ELSET='+part]
        lines+=[str(k+1)+','+','.join(map(str,elements[k,:4]+1)) for k in np.flatnonzero(m['p']==i)]
    lines+=['*ELSET,ELSET=ALLE,GENERATE',f'1,{len(elements)},1','*NSET,NSET=FLOOR']
    lines+=[str(i+1) for i in corners if x[i,2]<150.00001]
    lines+=['*NODE',refs]
    (f/'mesh.inp').write_text('\n'.join(lines)+'\n')
    val=np.zeros_like(x)
    for l in loads.strip().splitlines():
        j,k,v=l.split(',')
        val[int(j)-1,int(k)-1]+=float(v)
    orig=val.copy()
    mids,ii=np.unique(elements[:,4:].ravel(),return_index=True)
    links=elements[:,[(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]].reshape(-1,2)[ii]
    for end in (0,1):np.add.at(val,links[:,end],val[mids]*.5)
    val[mids]=0
    assert np.allclose(orig.sum(0),val.sum(0)) and np.allclose(np.cross(x,orig).sum(0),np.cross(x,val).sum(0))
    loads='\n'+''.join(f'{i+1},{k+1},{val[i,k]:.12g}\n' for i,k in zip(*np.nonzero(val)))
    node=1+corners[np.argmin(np.linalg.norm(x[corners]-[0,-225,850],axis=1))]
 else:node=1+np.argmin(np.linalg.norm(x-[0,-225,850],axis=1))
 with (f/'mesh.inp').open('a') as stream:stream.write(f'*NSET,NSET=CENTER\n{node}\n')
 steps=''
 for j in range(5):
    steps+='*STEP,INC=32\n*STATIC\n1.,1.,0.001,1.\n'
    if j==2:steps+='*DLOAD\nALLE,GRAV,9810.,0.,0.,-1.\n'
    steps+='*CLOAD,OP=NEW'+raw+(loads if j==3 else '')
    steps+='*NODE PRINT,NSET=CENTER,FREQUENCY=1000\nU\n*NODE PRINT,NSET=FLOOR,TOTALS=ONLY\nRF\n*NODE FILE,NSET=ALLN,FREQUENCY=1000\nU\n*END STEP\n'
 (f/'loadcases.inp').write_text(steps)
 run(f)
 a=np.loadtxt(f/'main.sta',skiprows=2,ndmin=2)
 if a[-1,0]!=5 or abs(a[-1,4]-5)>1.e-6:raise RuntimeError('incomplete')
 shutil.copyfile(f/'main.dat',dest/f'native_{method}.txt')
if __name__=='__main__':native(sys.argv[1])
