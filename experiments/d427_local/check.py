import pandas as pd
import numpy as np
import cadquery as cq
from pathlib import Path
p=Path(__file__).parent
d=pd.read_csv(p/'out.csv').set_index('case')
assert len(d)==47 and d.index.is_unique and d.iloc[:,5:].notna().all().all()
for suffix in ['','_4','_3.3']:
    a,b=d.loc['base'+suffix],d.loc['p1'+suffix]
    assert .93<b.g/a.g<.95 and 1<b.uz_mm/a.uz_mm<1.02
    print(a.h,100*(b/a-1)[['g','uz_mm','p99_MPa','max_MPa']])
shape=cq.importers.importStep(str(p/'P1.step')).solids().vals()
assert len(shape)==1 and shape[0].isValid()
assert abs(shape[0].Volume()*.00785-d.loc['p1','g'])<.01
assert sum(f.geomType()=='CONE' for f in shape[0].Faces())==6
