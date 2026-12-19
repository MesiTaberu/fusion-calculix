"""D425 result bundle for GitHub and the StandFEM add-in."""
import sys, json, shutil, zipfile
import numpy as np, pandas as pd
from pathlib import Path
from src.d425_nl import CACHE,ROOT,dest,setup,solve,sha
from src.post import frd,vm
from src.deck import skin
from fusion_addin import ci_io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

def export(info,out,makezip=True):
 tag=info['tag']
 folder=CACHE/'d425'/info['hash']
 m=np.load(folder/'split.npz')
 x,e,p,names=(m[k] for k in ['x','e','p','names'])
 sol=np.load(folder/'solution.npz')
 u=sol['u']
 cp=pd.read_csv(folder/'contact.csv')
 bolts=pd.read_csv(folder/'fasteners.csv')
 t,part=skin(e,p)
 tri=t[:,[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]].reshape(-1,3)
 ids,inv=np.unique(tri.ravel(),return_inverse=True)
 nodal=list(frd(folder/'main.frd',len(x)))[-1]
 fields={'Umag':np.linalg.norm(u,axis=1),'VM':vm(nodal['STRESS']),'SXX':nodal['STRESS'][:,0],'EXX':nodal['TOSTRAIN'][:,0]}
 for k in range(3):fields['U'+'XYZ'[k]]=u[:,k]
 for key,v in [('Pressure',cp.pressure),('Opening',cp.gap.clip(lower=0))]:
    values=np.zeros(len(x))
    for side in ['I','J']:np.maximum.at(values,cp[side],v)
    fields[key]=values
 if makezip:
    surface=dict(ids=ids+1,x=x[ids],u=u[ids],tri=inv.reshape(-1,3),parts=part.repeat(4),names=names,fields={k:v[ids] for k,v in fields.items()},lut=matplotlib.colormaps['turbo'](np.linspace(0,1,256),bytes=True))
    job=json.loads((CACHE/'jobs'/info['job']/'input.json').read_text())
    metadata=dict(variant='d425',material='orthotropic',mesh=tag[0],connection='joint',case=info['case'],study_id=tag,job=info['hash'],step_sha256=job['shape']['step'],units='mm',origin=[0,0,0])
    path=out/(tag+'.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('metadata.json',json.dumps(metadata))
        z.write(ROOT/'variants/d425/cad/parts.json','component_map.json')
        z.writestr(info['case']+'.surface.json',json.dumps(surface,default=lambda t:t.tolist(),allow_nan=False,separators=(',',':')))
    ci_io.load(ROOT,next(iter(ci_io.index(path).values())))
 fig,axes=plt.subplots(3,2,figsize=(11,13),layout='constrained')
 fig.suptitle(f'D425   /   {tag}    •    C3D10    •    {info["dof"]:,} DOF    •    {info["hash"][:10]}',weight='bold')
 ax=axes[0,0]
 a=tri[np.all(abs(x[tri,1]+450)<1e-5,axis=1)]
 edges,n=np.unique(np.sort(a[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)),axis=0,return_counts=True)
 ax.add_collection(LineCollection(x[edges[n==1]][:,:,[0,2]],colors='#20283d',linestyles='--',lw=.9,zorder=4))
 y=x+u*30
 c=ax.tripcolor(y[:,0],y[:,2],a,fields['Umag'],shading='gouraud')
 ax.set_title('Front   /   deformation x30   /   |U| mm')
 ax.set_aspect('equal')
 fig.colorbar(c,ax=ax,shrink=.75)
 ax=axes[0,1]
 a=tri[np.all(x[tri,2]>849.9999,axis=1)]
 c=ax.tripcolor(x[:,0],x[:,1],a,u[:,2],shading='gouraud',cmap='RdBu_r')
 ax.set_title('Top   /   vertical displacement mm')
 ax.set_aspect('equal')
 fig.colorbar(c,ax=ax,shrink=.75)
 v=x[e[:,:4]]
 w=np.linalg.det(v[:,1:]-v[:,:1])
 mask=p>=4
 peak=vm(sol['ip']).max(1)
 for ax,idx in zip(axes[1],[np.argmax(peak*((p>=4)&(p<8))),np.argmax(peak*(p>=8))]):
    sel=p==p[idx]
    mid=v[sel].mean(1)
    val=peak[sel]
    order=val.argsort()
    c=ax.scatter(mid[order,0],mid[order,2],c=val[order],s=7,cmap='inferno',vmin=0,vmax=max(peak[mask]))
    ax.set_title(f'{names[p[idx]]}   /   peak IP von Mises MPa')
    ax.set_aspect('equal')
    fig.colorbar(c,ax=ax,shrink=.75)
 ax=axes[2,0]
 ii=cp.pressure.argsort().values
 pos=x[cp.I.values[ii]]
 c=ax.scatter(pos[:,0],pos[:,2],c=cp.pressure.values[ii],s=6,cmap='magma')
 ax.set_title('Contact pressure MPa   /   front projection')
 ax.set_aspect('equal')
 fig.colorbar(c,ax=ax,shrink=.75)
 ax=axes[2,1]
 ax.plot(np.arange(1,49),bolts.axial,'o-',ms=3,label='Axial')
 ax.plot(np.arange(1,49),bolts.shear,'o-',ms=3,label='Shear')
 ax.set(xlabel='Fastener ID',ylabel='N',title='Fastener reactions')
 ax.legend()
 for ax in axes.ravel():ax.grid(alpha=.12)
 fig.savefig(out/(tag+'.png'),dpi=160)
 plt.close(fig)
 sort=peak[mask].argsort()
 wt=w[mask][sort].cumsum()
 return peak[mask][sort[np.searchsorted(wt,.99*wt[-1])]]

def execute(level,case):
 if level not in ('A','B','C') or case not in ('LC04','LC11','LC05'):raise ValueError()
 out=ROOT/'out/d425'
 out.mkdir(parents=True,exist_ok=True)
 b=setup(level)
 prev=None
 rows=[]
 for name in ['tighten','equilibrium','gravity',case,'unload']:
    prev=solve(b,level,name,case,prev=prev,seat=case=='LC05',law='tension' if case=='LC05' else 'force_N')
    info=json.loads((prev/'info.json').read_text())
    if name==case:
        export(info,out)
    for suffix in ('history.csv','info.json','fasteners.csv'):
        shutil.copyfile(prev/suffix,out/(name+'_'+suffix))
    rows.append(info)
 df=pd.DataFrame(rows)
 df.to_csv(out/'summary.csv',index=False)
 r=rows[3]
 note="90°皿面のせん断上限を適用。軸の孔当たりと摩擦は含まない。" if case=="LC05" else "せん断ばね1000 N/mm。"

 (out/'report.md').write_text(f"""## D425 {case} / {level}

天板鉛直 {r['uz']:.4f} mm、鋼材 {r['steel']:.2f} MPa、最大軸力 {r['T']:.2f} N。{note} 初期締結は仮定値。実測未校正。
反力残差 {r['residual_N']:.3g} N、モーメント残差 {r['moment_Nmm']:.3g} N mm。
""",encoding='utf8')
if __name__=='__main__':execute(*sys.argv[1:])
