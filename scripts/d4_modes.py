from pathlib import Path
import numpy as np,json
from src.deck import faces
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image,ImageDraw
mpl.rcParams.update({'font.family':'Yu Gothic','axes.unicode_minus':False})
out=Path('results/D4_VV')
fig=plt.figure(figsize=(13.2,9),dpi=120,facecolor='#f6f8fa')
fig.text(.04,.942,'D4    /    鉛直荷重による変形',size=21,weight='bold',color='#162c46')
fig.text(.96,.947,'底面固定   •   自重込み   /   698,262 自由度',ha='right',size=12)
fig.text(.04,.885,'正面   ｜   破線は元の形状、色は最終状態の合成変位（mm）',size=11)
items=[]
for i,(c,name,xy) in enumerate([('LC04','中央 1000 N',(0,-225)),('LC11','全面 400 N ＋ 手前 500 N',(0,-400)),('LC05','右手前 1000 N',(260,-400))]):
 r=json.loads((out/('B_'+c+'.json')).read_text())
 f=Path('.femcache/jobs')/r['job']/'results/fine/joint'/c
 m=np.load(f/'split.npz');x=m['x'];u=np.load(f/'solution.npz')['u']
 e=m['e'][m['p']<4]
 t=e[:,faces].reshape(-1,6)
 t=t[:,[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]].reshape(-1,3)
 left=.025+i*.32
 ax=fig.add_axes([left,.443,.31,.39],aspect='equal',xlim=(-405,565),ylim=(120,910))
 ax.axis('off')
 ax.set_title(c+'    '+name,fontsize=13,weight='bold',color='#183554')
 a=t[(abs(x[t,1]+450)<1e-4).all(1)]
 edge,count=np.unique(np.sort(a[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)),axis=0,return_counts=True)
 seg=edge[count==1]
 ax.add_collection(LineCollection(x[seg][:,:,[0,2]],colors='#334155',linestyles='dashed',lw=1.05,zorder=6))
 ax.plot([-280,280],[148,148],lw=2,c='#233c54')
 ax.annotate('',(xy[0],852),(xy[0],905),arrowprops=dict(arrowstyle='-|>',lw=2,color='#c03925'))
 items.append((ax,x,u,a,seg))
 fig.text(left+.155,.425,'全体最大  %.3f mm'%r['max_norm'],ha='center',size=12,weight='bold')
 b=t[(abs(x[t,2]-850)<1e-4).all(1)]
 ax2=fig.add_axes([left+.02,.093,.27,.25],aspect='equal')
 ax2.axis('off')
 ax2.tripcolor(x[:,0],x[:,1],b,u[:,2],shading='gouraud',cmap='RdBu_r',vmin=-.9,vmax=.9)
 ax2.add_patch(plt.Circle(xy,50,fill=False,color='#151c2d',lw=1.2,ls='--'))
 v=u[np.unique(b),2]
 print(c,v.min(),v.max())
 fig.text(left+.155,.084,'下向き %.3f mm   /   上向き %.3f mm'%(-v.min(),max(v.max(),0)),ha='center',fontsize=10)
fig.text(.04,.365,'天板上面   ｜   手前が下、破線は部分荷重の範囲、色は最終状態の鉛直変位（mm）',size=11)
for pos,cmap,lo,hi,ticks in [([.64,.891,.31,.012],'viridis',0,4.2,[0,1,2,3,4.2]),([.32,.039,.36,.012],'RdBu_r',-.9,.9,[-.9,-.45,0,.45,.9])]:
 fig.colorbar(mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(lo,hi),cmap=cmap),cax=fig.add_axes(pos),orientation='horizontal',ticks=ticks).ax.tick_params(labelsize=9)
fig.text(.28,.04,'沈下',ha='right')
fig.text(.72,.04,'上昇')
frames=[]
for k in range(21):
 mult=2*k
 artists=[]
 for ax,x,u,a,seg in items:
  y=x+mult*u
  artists.append(ax.tripcolor(y[:,0],y[:,2],a,np.linalg.norm(u,axis=1),shading='gouraud',cmap='viridis',vmin=0,vmax=4.2))
  artists.append(ax.add_collection(LineCollection(y[seg][:,:,[0,2]],colors='#1b3544',lw=.55)))
 artists.append(fig.text(.5,.885,'変形表示  ×%02d'%mult,size=12,weight='bold'))
 fig.canvas.draw()
 img=Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert('RGB')
 if k==20:img.save(out/'modes.png')
 frames.append(img.resize((1188,810),Image.Resampling.LANCZOS))
 for a in artists:a.remove()
frames[0].save(out/'modes.gif',save_all=True,append_images=frames[1:]+frames[-2:0:-1],duration=[800]+[75]*19+[1800]+[75]*19,loop=0)
