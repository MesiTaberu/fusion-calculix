"""D427 local plate on compression-only foundation. Deterministic screening, not strength certification."""
import numpy as np,pandas as pd
from pathlib import Path
from scipy.special import comb
root=Path('docs/results/d427');root.mkdir(parents=True,exist_ok=True)
keys='L R belly waist tip x1 y1 x2 y2 x3 y3'.split()
def curve(x,t):
    L,R,b,w,r=x[:5]
    P=np.array([R,R,b,w,r,np.zeros_like(R)])
    return 8+(L-8)*(2*t-t*t),sum(P[i]*comb(5,i)*(1-t)**(5-i)*t**i for i in range(6))

def search(seed=427,count=220000):
    rng=np.random.default_rng(seed)
    X=np.round(rng.uniform([86,24,13,9,8,20,9,20,-14,54,-4],[102,30,23,19,14,26,14,26,-9,78,4],(count,11))*2)/2
    L,R,b,w,r,a,y,c,z,d,u=X.T
    valid=(b<=R)&(w<=b)&(r<=w)&(y-z>=18)&(d+11<=L)&(5*r>np.sqrt(16*(L-8)))
    X=X[valid]
    x,h=curve(X.T,np.linspace(0,1,129)[:,None])
    keep=np.ones(len(X),bool)
    for i in [5,7,9]:
        keep&=np.min((x-X[:,i])**2+(h-abs(X[:,i+1]))**2,axis=0)>=11**2
    area=2*(np.trapezoid(h,x,axis=0)+8*X[:,1])
    keep&=(area<=3850)&(area>=2300)
    X=X[keep]
    print('feasible',len(X))
    result=[]
    for chunk in np.array_split(X,1+len(X)//120):
        result.append(evaluate(chunk))
    res=pd.DataFrame(np.vstack(result),columns=keys+'area axial pressure rotation shear_index steel_index'.split())
    # Equal normalized objectives across both moment directions, seat load and weight.
    sub=res.iloc[:,11:]
    res['score']=(sub/sub.median())@np.array([.21,.18,.12,.09,.19,.21])
    res['score']+=.4*(res.pressure/res.pressure.median()-1)+.35*(res.axial/res.axial.median()-1)
    res.sort_values('score').to_csv(root/'long.csv',index=False)
    return res.sort_values('score')
def evaluate(X):
    n=len(X)
    x,h=curve(X.T,np.linspace(0,1,25)[:,None])
    m=((x[1:]+x[:-1])/2).T
    b=((h[1:]+h[:-1])/2).T
    area=2*b*np.diff(x,axis=0).T
    y=(b[:,:,None]*np.linspace(-.9,.9,10)).reshape(n,-1)
    x=np.repeat(m,10,axis=1)
    k=20*np.repeat(area/10,10,axis=1)
    A=np.stack([x*0+1,x,y],axis=2)
    H=np.stack([X[:,5::2]*0+1,X[:,5::2],X[:,6::2]],axis=2)
    for i in range(3):k[(x-H[:,i,1,None])**2+(y-H[:,i,2,None])**2<3.3**2]=0
    def mul(a,b):return (a@b[...,None])[...,0]
    def solve(c,z):return mul(np.linalg.inv(c),z)
    At,Ht=A.transpose(0,2,1),H.transpose(0,2,1)
    def mat(D):
        return At@(A*(k*D)[:,:,None])
    def response(f):
        init=np.tile([18.648,18.648,16.611],(n,1))
        v=solve(mat(1),[8.804,-66.58,0]-mul(Ht,init))
        for _ in range(6):v=solve(mat(mul(A,v)<0),[8.804,-66.58,0]-mul(Ht,init))
        offset=init-7300*mul(H,v)
        for _ in range(15):
            on=offset+7300*mul(H,v)>0
            v=solve(mat(mul(A,v)<0)+7300*Ht@(H*on[:,:,None]),f-mul(Ht,on*offset))
        force=np.maximum(0,offset+7300*mul(H,v))
        gap=mul(A,v)
        err=abs(mul(Ht,force)+mul(At,k*np.minimum(0,gap))-f).max(1)
        out=np.stack([force.max(1),-20*gap.min(1),abs(v[:,1])],axis=1)
        out[err>.001]=np.inf
        return out
    worst=np.maximum.reduce([response([36.53,-7539.14,sign*421.53]) for sign in [-1,1]])
    L,R,B,W,r,a,y,c,z,d,u=X.T
    # bolt group moment per unit transverse shear when distal seat lifts
    span=np.hypot(a-c,y-z)
    shear=1/span+abs(y+z)/span**2+abs(u)/2000
    # net section stress proxy at root holes
    section=np.linspace(14,39,101)[:,None]
    _,profile=curve(X.T,1-np.sqrt(1-(section-8)/(L-8)))
    net=2*profile-2*sum(np.sqrt(np.maximum(0,36-(section-q)**2)) for q in (a,c))
    steel=1/net.min(0)+0.001*abs(y+z)
    return np.c_[X,area.sum(1)+16*R,worst,shear,steel]
if __name__=='__main__':print(search().head(4).round(4).to_string(index=False))
