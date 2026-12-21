from .plots import *
def compare():
 r=pd.read_csv(out/'runs.csv')
 r=r[(r.load=='front1000')&(r.retained==.3)].set_index('model')
 k=['umax','rotation','T','V','steel','pressure','center']
 tol=np.array([1,1,3,3,5,5,.5])
 groups=[];con=[]
 for name in r.index:
    if 'C-'+name not in r.index or 'B-'+name not in r.index:continue
    a=r.loc[[name,'B-'+name,'C-'+name]].copy()
    a['id']=name;a['level']=list('ABC')
    groups.append(a)
    for field,t in zip(k,tol):
        y=abs(a[field].to_numpy());delta=100*np.diff(y)/y[:-1]
        con.append(dict(id=name,metric=field,A=y[0],B=y[1],C=y[2],AB=delta[0],BC=delta[1],limit=t,
          stable=max(abs(delta))<=t,monotone=np.prod(delta)>0,spread_pct=np.ptp(y)*100/y[-1]))
 z=pd.DataFrame(con);z.to_csv(out/'convergence.csv',index=False)
 q=pd.concat(groups)
 q.to_csv(out/'fine.csv')
 frame=q[q.level=='C'].set_index('id')
 imp=100*(1-frame[k]/frame.loc['reference',k]);imp.to_csv(out/'fine-gain.csv')
 fig,ax=plt.subplots(3,1,figsize=(6,9),layout='constrained')
 for a,key,label in zip(ax,['umax','V','steel'],['Displacement / mm','Shear / N','Steel / MPa']):
    for name in ['reference','margin','trim','cost','rotation']:
        g=q[q.id==name]
        if len(g):a.plot(g.dof/1e3,g[key],'.-',label=name)
    a.set_title(label);a.set_xlabel('DOF  × 1000')
 ax[0].legend(ncol=3,fontsize=8)
 save(fig,'mesh.png')
def preference():
 q=pd.read_csv(out/'ranking.csv',index_col=0)
 w=pd.Series(dict(T=10,V=10,cv=5,wood=10,pressure=5,steel=5,good=7,bolt=8,umax=12,rotation=8,kg=6,count=5,cost=5,loss=2,robust=2))*.96
 w['creep']=4
 q['creep']=q.creep_mm/q.loc['reference','creep_mm']
 m=q[w.index].to_numpy()
 assert np.allclose(m@w/100,q.overall)
 rng=np.random.default_rng(428)
 a=rng.uniform(.75,1.25,(len(w),20000))*w.values[:,None]
 scores=m@(a/a.sum(0))
 b=pd.DataFrame(index=q.index)
 b['share_first']=np.bincount(scores.argmin(0),minlength=len(m))/scores.shape[1]
 b['min']=scores.min(1);b['max']=scores.max(1)
 b.to_csv(out/'preferences.csv')
 from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
 sel=NonDominatedSorting().do(q[['kg','durable','stiff']].to_numpy(),only_non_dominated_front=True)
 q.iloc[sel].to_csv(out/'pareto-fem.csv')
if __name__=='__main__':compare();preference()
