from pathlib import Path
import numpy as np, pandas as pd,json
from src.post import vm
from scripts.d426 import designs,rank,simulate
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path('docs/results/d426')
names=['base','LC11','front1000']
def summarize():
 table=[]
 for label,root in [('D425',Path('.femcache/durability/A')),('D426',out/'100'),
                    ('D425-aged',out/'d425aged'),('D426-aged',out/'d426aged')]:
    for case in names:
        path=root/case
        if not (path/'info.json').exists():continue
        j=json.loads((path/'info.json').read_text())
        raw=Path('.femcache/d425')/j['hash']
        f=pd.read_csv(path/'fasteners.csv')
        c=pd.read_csv(raw/'contact.csv')
        peak=c[c.label=='UpperRFront_SideR'].pressure.max()
        with np.load(raw/'split.npz') as m:
            p=m['p']
            steel=vm(np.load(raw/'solution.npz')['ip'][p>=4])
            i,k=np.unravel_index(steel.argmax(),steel.shape)
            el=np.flatnonzero(p>=4)[i]
            v=m['x'][m['e'][el,:4]]
            xyz=.1381966011250105*v.sum(0)+.447213595499958*v[k]
            part=m['names'][p[el]]
        assert j['residual_N']<.05 and j['moment_Nmm']<1 and j['minJ']>0
        table.append(dict(model=label,load=case,avg_N=f.axial.mean(),right_MPa=peak,
                  p99=np.percentile(steel,99),peak_part=part,x=xyz[0],y=xyz[1],z=xyz[2],**j))
 df=pd.DataFrame(table)
 df.to_csv(out/'comparison.csv',index=False)
 print(df[['model','load','avg_N','umax','rotation','T','V','right_MPa','steel','p99']].round(4).to_string(index=False))
 if len(df)!=12:return
 for key in ['D425','D426']:
    t=df[df.load=='base'].set_index('model').avg_N
    assert abs(t[key+'-aged']/t[key]-.30)<.0001
 fig,axs=plt.subplots(3,2,figsize=(8,10),layout='constrained')
 for ax,col,desc in zip(axs.flat,['umax','rotation','T','V','right_MPa','steel'],
   ['Displacement [mm]','Joint rotation [deg]','Bolt tension [N]','Bolt shear [N]','Right front side contact [MPa]','Steel peak [MPa]']):
    for i,key in enumerate(['D425','D426']):
        v=df[df.model.str.startswith(key)&(df.load!='base')][col]
        bars=ax.bar(np.arange(4)+.38*(i-.5),v,.38,color=['#476286','#c46032'][i],label=key)
        ax.bar_label(bars,fmt='%.3g',fontsize=8)
    ax.set_xticks(range(4),['LC11','Front','LC11','Front'])
    ax.axvline(1.5,c='gray',lw=.8)
    ax.set_xlabel('Initial                30% retained')
    ax.set_title(desc)
    ax.set_ylim(0,ax.get_ylim()[1]*1.25)
 axs[0,0].legend(ncol=2,fontsize=8)
 fig.suptitle('D426 vs D425   |   3D CalculiX   |   Front = 1000 N')
 fig.savefig(out/'comparison.png',dpi=210)
if __name__=='__main__':
 x=designs()
 t=pd.DataFrame(x,columns='L W R root tip gap diameter length'.split())
 for n in [3,5,10,20]:
    v=simulate(np,x,n)
    t['score'+str(n)]=rank(v)
 t.to_csv(out/'grid.csv',index_label='id')
 summarize()
