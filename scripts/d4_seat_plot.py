from pathlib import Path
import pandas as pd,numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import PowerNorm
plt.rcParams['font.family']='Yu Gothic'
out=Path('results/D4_seat')
fig,axes=plt.subplots(2,3,figsize=(11,7))
fig.subplots_adjust(top=.85,bottom=.16,hspace=.42)
fig.suptitle('D4   /   皿穴の接触面圧    右手前 1000 N',size=17,weight='bold')
for col,pre in enumerate([0,100,300]):
 d=pd.read_csv(out/f'LC05_{pre}.csv')
 a=axes[0,col]
 A=d.pivot(index='depth',columns='angle',values='pressure')
 theta=np.linspace(0,2*np.pi,51)
 r=5-A.index.to_numpy()
 v=np.c_[A.values,A.values[:,-2::-1]]
 cmap=plt.get_cmap('inferno').copy()
 cmap.set_under('#e2e8ee')
 def edges(z):return np.r_[z[0],(z[1:]+z[:-1])/2,z[-1]]
 t=edges(theta)
 h=a.pcolormesh(np.outer(edges(r),np.cos(t)),np.outer(edges(r),np.sin(t)),v,cmap=cmap,norm=PowerNorm(.5,vmin=.001,vmax=80))
 a.set_title(f'追加軸力 {pre} N',weight='bold')
 a.set_aspect('equal')
 a.axis('off')
 a.annotate('',(1.6,0),(-1.6,0),arrowprops=dict(arrowstyle='->',lw=2))
 a.text(0,-.9,'せん断',ha='center')
 a=axes[1,col]
 for angle,color in [(0,'#ba421e'),(180,'#2a6697')]:
    a.plot(A.index,A[angle],'-o',color=color,label='矢印側' if angle==0 else '反対側')
 a.set(ylim=(-2,82),xticks=[0,.45,.9,1.35,1.8,2.25],xlabel='皿入口からの深さ（mm）')
 a.grid(alpha=.2)
 if col==0:a.set_ylabel('面圧（MPa）');a.legend()
fig.colorbar(h,cax=fig.add_axes([.31,.055,.38,.018]),orientation='horizontal',ticks=[1,5,10,20,40,60,80])
fig.text(.26,.05,'灰色は離間',ha='right')
fig.text(.72,.05,'MPa')
fig.savefig(out/'seat.png',dpi=165)
