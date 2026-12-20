"""D425 global static active set with secant thread transfer and locked shortening."""
import numpy as np,pandas as pd,json,sys,shutil,time,psutil
from .jobs import ROOT,CACHE,prepare,cwd,sha,key
from .connect import build
from .post import dat,vm,frd
from .solve import run
from .wood import library
from .metrics import rotation
from .vv import center
from pathlib import Path
curve=ROOT/'docs/results/thread_vv/curve.csv'
dest=ROOT/'docs/results/d425'
sizes={'A':(36,8,3.8),'B':(29,6.5,3),'C':(22,5,2.2)}
def setup(level):
 h,s,d=sizes[level]
 b=prepare('d425','fine','orthotropic',['LC04','LC11','LC05'],dict(distribution=dict(radius=5.5),mesh_override=dict(fine=h,steel_mm=s,hole_mm=d)))
 with cwd(b):
    for case in ['LC04','LC11','LC05']:build('fine',case)
 return b

def spring(displacement,rubber,law):
 table=pd.read_csv(curve)
 x=table.displacement_mm.values
 y=table['force_N' if law=='tension' else law].values
 if not (np.all(np.diff(x)>0) and np.all(np.diff(y)>0)):raise ValueError('curve domain')
 if np.max(abs(displacement))>max(x):raise ValueError('outside thread study')
 k=np.full(len(displacement),2000.)
 # compression branch retained for legacy comparison
 active=rubber & (displacement>=0)
 z=np.maximum(displacement[active],1.e-9)
 k[active]=np.interp(z,x,y)/z
 if law=="tension":k[displacement<0]=1.e-5
 return k

def solve(b,level,stage,case='LC04',pre=100.,law='force_N',prev=None,large=False,gap=0.,seat=False,durability=None):
 start=time.monotonic()
 work=b/'results/fine/joint'/case
 tag=f'{level}_{stage}'
 code=key([sha(__file__),sha(curve),b.name,stage,case,pre,law,large,gap,seat,prev.name if prev else None])
 if durability is not None:code=key([code,durability,sha(ROOT/'src/durability.py'),level])
 f=CACHE/'d425'/code
 f.mkdir(parents=True,exist_ok=True)
 if (f/'info.json').exists():
    print('reuse',tag);return f
 for t in work.iterdir():
    if t.suffix in ['.inp','.csv','.npz','.json']:shutil.copyfile(t,f/t.name)
 m=np.load(f/'split.npz')
 x,e,p,names=[m[k] for k in ['x','e','p','names']]
 slots=pd.read_csv(f/'slots.csv')
 assert len(slots)==48 and slots.offset.max()<1.e-6
 cp=pd.read_csv(f/'patches.csv')
 ns=slots[['nx','ny','nz']].values
 nc=cp[['nx','ny','nz']].values
 rubber=~slots.label.str.endswith('_Oak').values
 refs=json.loads((f/'weights.json').read_text())
 contacts=np.array((f/'contacts.inp').read_text().splitlines()).reshape(-1,5)
 con=(f/'connections.inp').read_text().splitlines()
 axrows=[i+1 for i,l in enumerate(con) if l=='1,1' and con[i-1].startswith('*SPRING')]
 assert len(axrows)==48
 loads=(f/'loadcases.inp').read_text().split('*CLOAD,OP=NEW')[1].split('*INCLUDE')[0]
 applied=np.zeros_like(x)
 if stage.startswith('LC'):
    for line in loads.strip().splitlines():
        j,k,v=line.split(',')
        applied[int(j)-1,int(k)-1]+=float(v)
 if durability is not None:
    from .durability import vertical
    applied=vertical(m,durability)
 grav=stage not in ['tighten','equilibrium']
 initgap=np.where(cp.label.str.startswith(('Lower','Upper')),gap,0.)
 kc=cp.area.values*20.
 active=np.ones(len(cp),bool)
 u=np.zeros_like(x)
 if prev:
    u=np.load(prev/'solution.npz')['u']
    active=np.load(prev/'solution.npz')['active']
 def relative(u):
    v=np.array([np.array(w)@u[ids] for ids,w in refs])
    return v[::2]-v[1::2]
 def normal(u):return ((u[cp.I]-u[cp.J])*nc).sum(1)
 short=pre/(spring(np.zeros(48),rubber,law) if law else np.full(48,2000.))
 def seat_k(du,ka):
    axial=(du*ns).sum(1)
    slip=np.linalg.norm(du-axial[:,None]*ns,axis=1)
    force=np.maximum(0.,ka*(axial+short))
    return np.clip(force/np.maximum(slip,1.e-12),1.e-5,1000.),slip
 history=[]
 outputs=(work/'outputs.inp').read_text()
 relax=0.45 if pre<10 and seat else 1.
 old=None
 prev_delta=None
 for it in range(100):
    ext=(relative(u)*ns).sum(1)+short
    ka=spring(ext,rubber,law) if law else np.full(48,2000.)
    kt=seat_k(relative(u),ka)[0] if seat else np.full(len(slots),1000.)
    if old is not None and relax<1:kt=relax*kt+(1-relax)*old
    if it>=5 and it%3==2 and prev_delta is not None:
        delta=kt-old
        ratio=delta/np.where(abs(prev_delta)>1.e-7,prev_delta,1.)
        mask=(ratio>.35)&(ratio<.997)&(kt<999.99)&(kt>1.e-4)
        kt=np.clip(kt+np.where(mask,delta*ratio/np.maximum(1.-ratio,.04),0.),1.e-5,1000.)
    prev_delta=kt-old if old is not None else None
    old=kt.copy()
    for i,k in zip(axrows,kt):
        assert con[i+4]=='2,2' and con[i+9]=='3,3'
        con[i+5]=con[i+10]=f'{k:.10f}'
    for i,k in zip(axrows,ka):con[i]=f'{k:.10f}'
    (f/'connections.inp').write_text('\n'.join(con)+'\n')
    (f/'contacts.inp').write_text('\n'.join(contacts[active].ravel())+'\n')
    F=applied.copy()
    for i,(ids,w) in enumerate(refs):
        j=i//2
        F[ids]+=(-1 if i%2==0 else 1)*np.outer(w,ns[j]*ka[j]*short[j])
    if gap:
        bias=-(kc*active*initgap)[:,None]*nc
        np.add.at(F,cp.I,bias);np.add.at(F,cp.J,-bias)
    extra=''.join(f'{j+1},{k+1},{F[j,k]:.12g}\n' for j,k in zip(*np.nonzero(F)))
    step=('*STEP,NLGEOM' if large else '*STEP')+'\n*STATIC\n1.,1.,1.e-5,1.\n'
    if grav:step+='*DLOAD,OP=NEW\nALLE,GRAV,9810,0.,0.,-1.\n'
    (f/'loadcases.inp').write_text(step+'*CLOAD,OP=NEW\n'+extra+'*INCLUDE,INPUT=outputs.inp\n*END STEP\n')
    run(f)
    rec=list(dat(f/'main.dat'))
    U,RF,S,H=rec[-4:]
    u=U[:,1:]
    assert len(u)==len(x) and np.isfinite(u).all()
    opening=normal(u)+initgap
    violation=max(np.where(active,np.maximum(opening,0),np.maximum(-opening,0)))
    du=relative(u)
    dx=(du*ns).sum(1)
    knew=spring(dx+short,rubber,law) if law else ka
    err=max(abs((knew-ka)*(dx+short)))
    target,slip=seat_k(du,knew)
    if seat:err=max(err,max(abs((target-kt)*slip)))
    stats=json.loads((f/'done.json').read_text())
    history.append([it,int(active.sum()),violation,err,stats['peakRSS'],stats['seconds']])
    pd.DataFrame(history,columns='it active violation_mm constitutive_N rss seconds'.split()).to_csv(f/'history.csv',index=False)
    print(tag,history[-1],flush=True)
    clamp=durability.get('clamp') if durability else None
    if clamp:
        diff=clamp-(ka*(dx+short)).mean()
        if abs(diff)>.002:
            pre+=diff*1.48
            short=pre/spring(np.zeros(48),rubber,law)
    if violation<1.e-6 and err<.01 and it%3!=2 and (not clamp or abs(diff)<=.002):break
    active=np.where(abs(opening)<1e-7,active,opening<0)
 else:raise RuntimeError('contact iteration limit')
 ip=S[:,2:].reshape(-1,4,6)
 pressure=np.maximum(0,-opening)*20
 slots['ka']=ka
 slots['axial']=ka*(dx+short)
 slots['kt']=kt
 slots['slip_mm']=slip
 slots['shear']=kt*np.linalg.norm(du-dx[:,None]*ns,axis=1)
 if durability is not None:
    slots[['tx','ty','tz']]=kt[:,None]*(du-dx[:,None]*ns)
 slots.to_csv(f/'fasteners.csv',index=False)
 cp['pressure']=pressure
 cp['gap']=opening
 cp.to_csv(f/'contact.csv',index=False)
 np.savez(f/'solution.npz',u=u,active=active,ip=ip)
 v=x[e[:,:4]]
 J=np.linalg.det(v[:,1:]-v[:,:1])
 assert min(J)>0
 vol=J/6
 rho=library()
 mass=vol*np.array([rho[a]['rho']['value'] for a in ['Oak','Rubber','Rubber','Rubber']+['Steel']*8])[p]
 gb=-9810*grav*np.bincount(e.ravel(),weights=(mass[:,None]*np.array([-.05]*4+[.2]*6)).ravel(),minlength=len(x))
 floor=np.where(x[:,2]<x[:,2].min()+1.e-5)[0]
 reaction=RF[:,1:].copy()
 reaction[:,2]-=gb
 bal=applied.copy()
 bal[:,2]+=gb
 bal[floor]+=reaction[floor]
 energy=vol@H[:,2].reshape(-1,4).mean(1)
 workext=(u*F).sum()+gb@u[:,2]
 internal=2*energy+np.sum(active*kc*normal(u)**2)+np.sum(ka*dx**2+slots.shear**2/kt)
 top=x[:,2]>x[:,2].max()-1.e-5
 check=list(frd(f/'main.frd',len(x)))[-1]
 data=dict(tag=tag,job=b.name,hash=code,case=case,preload_setting=pre,law=law,seat_cap=seat,NLGEOM=large,gap=gap,
    nodes=len(x),dof=x.size,elements=len(e),minJ=J.min(),mass_kg=mass.sum()*1000,uz=abs(u[top,2]).max(),center=center(x,e[p==0],u),umax=np.linalg.norm(u,axis=1).max(),
    rotation=rotation(x,e,p,names,u),steel=vm(ip[p>=4]).max(),pressure=pressure.max(),contact_area=cp.area[pressure>0].sum(),opening=opening.max(),T=slots.axial.max(),Tmin=slots.axial.min(),V=slots.shear.max(),
    residual_N=abs(bal.sum(0)).max(),moment_Nmm=abs(np.cross(x+u*large,bal).sum(0)).max(),floor=abs(u[floor]).max(),
    energy_Nmm=energy,work_residual=None if large else abs(workext-internal)/max(abs(workext),1e-9),frd=abs(check['DISP']-u).max(),
    seconds=time.monotonic()-start,peak_MiB=max(z[4] for z in history)/2**20,iterations=len(history),contact_error=violation,curve_error=err)
 print(data,flush=True)
 if data['floor']>1.e-8 or data['residual_N']>.05 or data['frd']>1e-4:raise ValueError('balance or output')
 (f/'info.json').write_text(json.dumps(data,default=float,allow_nan=False,indent=2))
 return f

if __name__=='__main__':
 level=sys.argv[1]
 b=setup(level)
 stages=sys.argv[2:] or ['tighten','equilibrium','gravity','LC04','unload','LC11','LC05']
 prev=None
 for name in stages:
    case=name[:4] if name.startswith('LC') else 'LC04'
    prev=solve(b,level,name,case,0. if 'base' in name or 'curve' in name else 100.,None if 'base' in name else ('tension' if name.endswith('slack') else 'force_N'),prev,'large' in name)
    dest.mkdir(parents=True,exist_ok=True)
    for file in ['info.json','history.csv','fasteners.csv']:shutil.copyfile(prev/file,dest/(level+'_'+name+'_'+file))
