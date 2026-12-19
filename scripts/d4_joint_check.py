"""D4 force demand screen only. No certification or material assignment."""
from pathlib import Path
import numpy as np
import pandas as pd
out=Path('results/D4_joint')
out.mkdir(exist_ok=True)
d=pd.read_csv('results/D4_VV/screws.csv')
d=d[d.mesh==np.where(d.case=='LC11','C','B')].copy()
assert (d.groupby('case').size()==48).all()
d['part']=d.label.str.split('_').str[-1]
d['T_N']=d.axial.clip(lower=0)
d['V_N']=d.shear
d['nominal_bearing_MPa']=d.shear/(5*16)
d['nominal_interface_MPa']=d.T_N/(np.pi*5*16)
d['resultant_N']=np.hypot(d.T_N,d.V_N)
d['axis_to_side_end_min_mm']=np.nan
for length in [16,20]:
 z=d.z-length*d.nz
 side=d.part.str.startswith('Side')
 end=np.where(d.label.str.startswith('Upper'),820-np.maximum(z,d.z),np.minimum(z,d.z)-180)
 d.loc[side,f'end_along_grain_{length}_mm']=end[side]/np.cos(np.radians(10))
d=d.drop(columns='axis_to_side_end_min_mm')
d.to_csv(out/'loads.csv',index=False)
rows=[]
for G in [.45,.5,.55,.6]:
 for L in [12,14,16,20]:
    W=2850*G**2*(5/25.4)*(L/25.4)*4.448221615
    rows.append([G,L,W,d.T_N.max()/W])
pd.DataFrame(rows,columns=['assumed_G','thread_mm','AWC_screen_N','Tmax_over_screen']).to_csv(out/'screen.csv',index=False)
print(d.groupby(['case','part'])[['T_N','V_N','nominal_bearing_MPa','end_along_grain_16_mm','end_along_grain_20_mm']].agg({'T_N':'max','V_N':'max','nominal_bearing_MPa':'max','end_along_grain_16_mm':'min','end_along_grain_20_mm':'min'}).round(2).to_string())
print(d.loc[d.end_along_grain_16_mm<15,['case','label','T_N','V_N']].groupby('case').max())
print(np.round(rows,2))
