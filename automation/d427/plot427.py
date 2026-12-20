from automation.d427.search427 import curve, root
from automation.d427.score427 import ranks,scores
import matplotlib
matplotlib.use('Agg')
from matplotlib.font_manager import FontProperties
import matplotlib.pyplot as plt, pandas as pd, numpy as np
from pathlib import Path
import os
jp=FontProperties(fname=os.getenv('JP_FONT','C:/Windows/Fonts/YuGothB.ttc'))
screen=pd.concat([pd.read_csv(root/(n+'.csv')) for n in ['screen','long']],ignore_index=True)
df=pd.read_csv(root/'all.csv')
order=scores(df)
best=next(n for n in order.index if n.startswith('d427'))
ids=['d425','d426',best]
palette=['#637389','#16758A','#ac5325']
fg='#1b303c'
def outline(name):
 if name in ranks:
    row=screen.iloc[ranks[name]-1,:11].values
    x,y=curve(row,np.linspace(0,1,220))
    return np.r_[0,x],np.r_[row[1],y],row[5:].reshape(3,2),6
 L,R,r,a,z,m=(75,24,10,25,61,5) if name=='d425' else (85,27,13,22,57,6)
 t=np.arcsin((R-r)/(L-r-8))
 p=np.linspace(0,t,50);q=np.linspace(t,np.pi/2,100)
 return np.r_[0,8+R*np.sin(p),L-r+r*np.sin(q)],np.r_[R,R*np.cos(p),r*np.cos(q)],np.array([[a,9],[a,-9],[z,0]]),m
def part(ax,name,col):
 x,y,holes,m=outline(name)
 ax.fill(np.r_[x,x[::-1]],np.r_[y,-y[::-1]],edgecolor=col,fc=col+'20',lw=1.6)
 ax.plot([0,x[-1]],[0,0],lw=.6,c=col,ls='--')
 for i,(a,b) in enumerate(holes):
    for r,fc in [(m,col+'50'),(.55*m,'white')]:
        ax.add_patch(plt.Circle((a,b),r,fc=fc,ec=col,lw=1.1))
    ax.text(a,b,str(i+1),fontsize=8,ha='center',va='center',color=col)
 ax.set_xlim(-3,106);ax.set_ylim(-32,32);ax.set_aspect('equal');ax.axis('off')
 return f'{x[-1]:g} × {2*y[0]:g} mm   /   M{m}'
def label(x,y,s,size=13,col=fg,ha='left'):
 f.text(x,y,s,fontproperties=jp,fontsize=size,color=col,ha=ha,va='center')
f=plt.figure(figsize=(11,10),facecolor='#f8faf9')
label(.05,.951,'D427   金具の形状と締結力低下後の比較',23)
label(.05,.906,'片脚を同一縮尺で表示   /   左端は曲げ基準   /   脚長 × 幅   /   金具板厚 6 mm',13)
for i,n in enumerate(ids):
 x=.188+.312*i
 label(x,.844,n.upper(),17,palette[i],'center')
 spec=part(f.add_axes([x-.14,.608,.28,.23]),n,palette[i])
 label(x,.594,spec,13,palette[i],'center')
label(.05,.527,'前縁中央 1,000 N    ｜    締結力 30% 残存',18)
label(.05,.475,'評価量',13)
for x,n,c in zip([.40,.595,.79],ids,palette):label(x,.475,n.upper(),13,c,'right')
label(.956,.475,'対 D426',12,fg,'right')
tab=df[(df.load=='front1000')&(df.retained==.3)].set_index('model')
for j,(key,t,p) in enumerate([('side','側板接触圧  MPa',3),('T','最大軸力  N',1),('V','最大せん断力  N',1),('steel','鋼板応力  MPa',1),('rotation','接合回転角  °',3),('umax','最大変位  mm',3),('brackets','金具8枚の質量  kg',3)]):
 y=.426-j*.053
 f.add_artist(plt.Line2D([.05,.96],[y+.025]*2,color='#d7ddde',lw=.7,transform=f.transFigure))
 label(.05,y,t)
 for x,n in zip([.40,.595,.79],ids):label(x,y,f'{tab.loc[n,key]:.{p}f}',14,fg,'right')
 delta=(tab.loc[best,key]/tab.loc['d426',key]-1)*100
 label(.956,y,f'{delta:+.1f}%',13,'#157765' if delta<0 else '#ba4226','right')
label(.05,.045,'底面固定・自重と常設100 Nを含む。接触圧は前側左右の上部金具と側板の間の最大値。',11)
f.savefig(root/'compare.png',dpi=180);f.savefig(root/'thumb.png',dpi=60)
plt.close()
f=plt.figure(figsize=(10,10),facecolor='#f8faf9')
label(.05,.945,'D427    3D解析に進めた6案',20)
for i,n in enumerate(ranks):
 x=.065+.485*(i%2);y=.644-.308*(i//2)
 label(x,y+.23,n.upper(),15,'#ac5325' if n==best else fg)
 spec=part(f.add_axes([x,y,.35,.215]),n,'#ac5325' if n==best else '#537089')
 label(x+.15,y+.23,spec,12)
 label(x,y-.016,'   '.join(f'{j+1} ({a:g}, {b:g})' for j,(a,b) in enumerate(outline(n)[2])),11)
f.savefig(root/'options.png',dpi=175);f.savefig(root/'thumb2.png',dpi=55)
