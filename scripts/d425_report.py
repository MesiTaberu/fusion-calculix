"""Summarize only validated cases. Do not extrapolate irregular global meshes."""
from scripts.d425_ci import export,ROOT,CACHE,dest,plt,vm
import numpy as np,pandas as pd,json,shutil
from src.vv_fields import percentile
from src.d425_nl import sizes

def report():
    files=sorted(dest.glob('*_info.json'))
    rows=[]
    for src in files:
        a=json.loads(src.read_text())
        f=CACHE/'d425'/a['hash']
        m=np.load(f/'split.npz')
        x,e,p=m['x'],m['e'],m['p']
        sol=np.load(f/'solution.npz')
        v=x[e[:,:4]]
        vol=np.linalg.det(v[:,1:]-v[:,:1])/6
        a['h_eff']=(vol.mean())**(1/3)
        a['p99']=percentile(vm(sol['ip'][p>=4]).ravel(),np.repeat(vol[p>=4],4),99)
        a['solver']=json.loads((CACHE/'jobs'/a['job']/'input.json').read_text())['solver']['version']
        if a['tag'] in ['A_LC04','A_LC11','A_LC05_slack','A_LC05_cap','C_LC04','D_LC04']:
            out=ROOT/'out/d425'
            out.mkdir(exist_ok=True,parents=True)
            export(a,out)
            shutil.copy(out/(a['tag']+'.png'),dest)
        rows.append(a)
    df=pd.DataFrame(rows).set_index('tag')
    df.to_csv(dest/'summary.csv')
    q=df.loc[['A_LC04','B_LC04','C_LC04']]
    stats=[]
    fig,axes=plt.subplots(2,3,figsize=(11,6),layout='constrained')
    for k,label,ax in zip(['center','rotation','T','steel','p99','pressure'],['Center |Uz| [mm]','Rotation [deg]','Axial load [N]','IP peak [MPa]','Volume P99 [MPa]','Contact [MPa]'],axes.ravel()):
        y=q[k].abs().values
        a,b,c=y
        stats.append(dict(metric=k,A=a,B=b,C=c,AB_pct=100*(b/a-1),BC_pct=100*(c/b-1),spread=max(y)-min(y),monotone=(c-b)*(b-a)>0))
        ax.plot(q.dof.values/1000,y,'o-',color='#12756d')
        ax.set_title(label)
        ax.grid(alpha=.25)
        ax.ticklabel_format(useOffset=False)
        ax.set_xlabel('Structural DOF (thousands)')
    fig.suptitle('D425   /   LC04    •    global discretization check')
    fig.savefig(dest/'convergence.png',dpi=160)
    plt.close(fig)
    pd.DataFrame(stats).to_csv(dest/'convergence.csv',index=False)
    print(df[['uz','center','steel','T','V','pressure','p99','h_eff','moment_Nmm']].round(6).to_string())
    print(pd.DataFrame(stats).round(6).to_string(index=False))
    print('Max residuals',df[['work_residual','residual_N','moment_Nmm','frd']].max())

if __name__=='__main__':report()
