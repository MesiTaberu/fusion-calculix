import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from matplotlib.collections import PolyCollection
import cadquery as cq
fig,ax=plt.subplots(2,1,figsize=(6,7.6),layout='constrained')
for name,color in [('base','#f2a842'),('p1','#146e73')]:
    s=cq.importers.importStep('runs/'+name+'/part.step').solids().val()
    v,f=s.tessellate(.03,.1)
    pts=np.array([p.toTuple() for p in v])[f]
    a=pts[pts[:,:,2].min(axis=1)>819.99,:,:2]+[320,360]
    ax[0].add_collection(PolyCollection(a,facecolors=color,edgecolors=color,linewidths=.18))
ax[0].set(xlim=(-8,75),ylim=(-31,31),aspect='equal',title='D427d    /    Top arm    •    orange = removed in P1')
df=pd.read_csv('out.csv').query('h==5')
for d,c,label in [(df.iloc[1:33],'#8998aa','DOE'),(df.iloc[33:],'#146e73','NSGA-II + FEM'),(df[:1],'#f2a842','D427d')]:
    ax[1].scatter(d.g,d.uz_mm,s=38,c=c,label=label)
for x in ['p0','p1','0']:
    r=df[df['case']==x].iloc[0]
    ax[1].annotate(x.upper(),(r.g,r.uz_mm),xytext=(7,4),textcoords='offset points')
ax[1].legend(frameon=False)
ax[1].set(xlabel='Bracket mass (g)',ylabel='Weighted displacement (mm)',title='Isolated fitting   /   300 N   /   5 mm mesh')
for a in ax:
    a.spines[['right','top']].set_visible(False)
    a.grid(alpha=.16)
    a.set_axisbelow(True)
plt.savefig('screen.png',dpi=145)
