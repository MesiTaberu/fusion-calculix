"""Rebuild comparison from downloaded GitHub 2-file study artifacts."""
from pathlib import Path
import json,pandas as pd,numpy as np,sys
root=Path("docs/results/d427")
ranks=dict(d427a=1,d427b=3,d427c=2,d427d=41,d427e=2406,d427f=4219)
def gather(sources):
 rows=[]
 for folder in sources:
    p=Path(folder)
    meta=json.loads((p/'manifest.json').read_text())
    model=meta['model']
    parts=json.loads((p/'parts.json').read_text())
    brackets=sum(v['volume'] for k,v in parts.items() if k.startswith(('Upper','Lower')))*7.85e-6
    df=pd.read_csv(p/'comparison.csv')
    assert len(df)==6 and np.isfinite(df[['T','V','rotation','steel','umax']]).all().all()
    b=df[df.load=='base'].set_index('retained').avg_N
    assert abs(b[.3]/b[1]-.3)<.0001 and df.residual_N.max()<.05 and df.moment_Nmm.max()<1 and df.curve_error.max()<.01
    for rec in df.to_dict('records'):
        c=pd.read_csv(p/('1' if rec['retained']==1 else '0.3')/rec['load']/'contact.csv')
        seat=c[c.label.isin(['UpperLFront_SideL','UpperRFront_SideR'])]
        rec.update(model=model,brackets=brackets,side=seat.pressure.max(),right=c[c.label=='UpperRFront_SideR'].pressure.max(),
                   engine=meta['engine'],solver=meta['solver']['binary'],settings=meta['conditions'],step=meta['step'],sha=meta['sha'])
        rows.append(rec)
 df=pd.DataFrame(rows)
 for col in ['engine','settings','solver']:assert df[col].nunique()==1
 assert len(df)==6*df.model.nunique()
 df.to_csv(root/'all.csv',index=False)
 return df

def scores(df):
 # equal relative weights on five load responses and total bracket mass; both sides.
 z=df[df.load!='base'].set_index(['model','retained','load'])[['T','V','side','steel','rotation','brackets']]
 s=z.div(z.loc['d426'].reindex(z.index.droplevel(0)).values)
 means=s.mean(axis=1).groupby(['model','retained']).mean().unstack()
 means['score']=.3*means[1]+.7*means[.3]
 means.sort_values('score').to_csv(root/'score.csv')
 return means.sort_values('score')
if __name__=='__main__':
 df=gather(sys.argv[1:])
 print(scores(df))
 print(df[(df.load=='front1000')&(df.retained==.3)][['model','brackets','umax','rotation','T','V','side','steel']].round(4).to_string(index=False))
