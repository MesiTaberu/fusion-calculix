from local import solve
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np,sys,csv
sys.path.insert(0,'FEMbyGEN-HEAD/fembygen/design')
from Taguchi import Taguchipy
from scipy.stats import qmc
from sklearn.ensemble import ExtraTreesRegressor
from pymoo.core.problem import Problem
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize

lo=np.array([18.8,.20]*2); hi=np.array([23.5,.42]*2)
def run(job):
    i,x,m=job
    try:return solve(x,"runs/"+str(i),m)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        return [float("nan")]*4
def batch(jobs):
    with ProcessPoolExecutor(4) as pool:
        for (i,x,m),r in zip(jobs,pool.map(run,jobs)):
            row=[i,m,*(x if x is not None else ['']*4),*r]
            print(row,flush=True)
            with open('out.csv','a') as f:csv.writer(f).writerow(row)
def initial():
    a=Taguchipy(np.linspace(lo,hi,3).T,3).selection()
    x=np.vstack([a,qmc.scale(qmc.LatinHypercube(4,seed=7).random(23),lo,hi)])
    Path('out.csv').write_text('case,h,w_plus,k_plus,w_minus,k_minus,g,uz_mm,p99_MPa,max_MPa\n')
    batch([('base',None,5)]+[(i,v,5) for i,v in enumerate(x)])
if __name__=='__main__':initial()

def refine():
    import pandas as pd
    from sklearn.model_selection import KFold,cross_val_predict
    d=pd.read_csv('out.csv').iloc[1:33].dropna()
    assert len(d)>=24
    X=d.iloc[:,2:6].values;Y=d.iloc[:,6:9].values
    est=ExtraTreesRegressor(n_estimators=100,random_state=17)
    cv=cross_val_predict(est,X,Y,cv=KFold(5,shuffle=True,random_state=12))
    print('CV MAE',abs(cv-Y).mean(0),flush=True)
    est.fit(X,Y)
    class Search(Problem):
        def __init__(self):super().__init__(n_var=4,n_obj=3,xl=lo,xu=hi)
        def _evaluate(self,x,out,*args,**kwargs):out['F']=est.predict(x)
    r=minimize(Search(),NSGA2(pop_size=100),('n_gen',100),seed=4)
    idx=np.argsort(r.F[:,0])
    chosen=[]
    for i in idx:
        if all(np.linalg.norm((r.X[i]-z)/(hi-lo))>.18 for z in chosen):chosen.append(r.X[i])
    sample=np.array(chosen)[np.linspace(0,len(chosen)-1,min(len(chosen),6)).astype(int)]
    np.savetxt('predicted.csv',np.c_[sample,est.predict(sample)],delimiter=',',header='wp,kp,wm,km,g,uz,p99')
    batch([('p'+str(j),x,5) for j,x in enumerate(sample)])
    tbl=pd.read_csv('out.csv').dropna()
    picks=[tbl.loc[tbl.g.idxmin()],tbl[tbl['case'].str.startswith('p')].sort_values('g').iloc[0]]
    picks.append(tbl[tbl['case']=='p1'].iloc[0])
    for mesh in [4,3.3]:
        batch([(f'base_{mesh}',None,mesh)]+[(f'{q["case"]}_{mesh}',q.iloc[2:6].values.astype(float),mesh) for q in picks])
if __name__=='__main__':refine()
