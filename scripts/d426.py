"""Right-front side flange. mm, N, MPa. Positive w opens the pocket."""
import numpy as np
import itertools, time
# band[k,i] = K[i+k,i], one independent symmetric banded LDL per thread
kernel = r'''
extern "C" __global__ void band(double *mat,double *rhs,int n,int count){
 int id=blockIdx.x*blockDim.x+threadIdx.x;
 if(id>=count)return;
 double *a=mat+id*4*n,*b=rhs+id*n;
 for(int i=0;i<n;i++){
   double pivot=a[i];
   for(int j=i+1;j<n && j<=i+3;j++){
     double l=a[(j-i)*n+i]/pivot;
     b[j]-=l*b[i];
     for(int k=j;k<n && k<=i+3;k++)
       a[(k-j)*n+j]-=l*a[(k-i)*n+i];
     a[(j-i)*n+i]=l;
   }
 }
 for(int i=n-1;i>=0;i--){
   b[i]/=a[i];
   for(int j=i+1;j<n && j<=i+3;j++)b[i]-=a[(j-i)*n+i]*b[j];
 }
}'''
def linear(xp,band,rhs):
    if xp is np:
        from scipy.linalg import solveh_banded
        return np.stack([solveh_banded(a,b,lower=True) for a,b in zip(band,rhs)])
    m,n=rhs.shape
    v=rhs.copy()
    xp.RawKernel(kernel,'band')(((m+127)//128,),(128,),(band.copy(),v,np.int32(n),np.int32(m)))
    return v

# root normal, moment, equivalent shear from D425 UpperRFront_SideR
loads=np.array([[8.804,-66.58,1.776],[28.195,-3314.48,54.964],[40.566,-3976.39,62.64],
                [53.174,-5818.24,83.367],[30.564,-3293.85,56.322]])
baseline=[75,48,10,25,61,0,5,13]
def designs():
    rows=[baseline]
    for L,W,r,a,z,g,(d,h) in itertools.product([75,85,95],[48,54,60],[10,13],[22,25,28],
            [57,61,67,73,79],[0,.02,.05,.1],[(5,13),(6,13),(6,20)]):
        s=(W/2-r)/(L-r-8)
        if W/2-s*(a-8)-9*np.sqrt(1-s*s)<d+4 or L-z<d+7:continue
        if W*L>48*75*1.30 or 30-6-h-1<5:continue
        row=[L,W,r,a,z,g,d,h]
        if row!=baseline: rows.append(row)
    return np.array(rows,float)

def simulate(xp,rows,ref=3,scale=1.):
    # Mesh intervals split at screws. Two coincident root rows at y=+/-9.
    L,W,r,a,z,g,d,h=xp.asarray(rows).T
    R=W/2
    s=(R-r)/(L-r-8)
    def width(q):
        b=q-8
        return 2*xp.where(b<R[:,None]*s[:,None],xp.sqrt(xp.maximum(0,R[:,None]**2-b*b)),
            xp.where(q<(L-r+r*s)[:,None],(R[:,None]-s[:,None]*b)/xp.sqrt(1-s*s)[:,None],
            xp.sqrt(xp.maximum(0,r[:,None]**2-(q-(L-r)[:,None])**2))))
    pts=[a*0+7.15,a,z,L]
    q=xp.concatenate([(i[:,None]+(j-i)[:,None]*xp.arange(ref)/ref) for i,j in zip(pts,pts[1:])]+[L[:,None]],1)
    n=q.shape[1]
    dx=xp.diff(q,axis=1)
    b=width((q[:,1:]+q[:,:-1])/2)
    area=b*dx
    pad=lambda x:xp.pad(x,((0,0),(0,1)))
    trib=(pad(area)+xp.pad(area,((0,0),(1,0))))/2
    # Euler-Bernoulli element assembly in lower-band storage
    K=xp.zeros((len(rows),4,2*n))
    ei=205000*b*6**3/12
    for i,j,c,p in [(0,0,12,3),(1,0,6,2),(1,1,4,1),(2,0,-12,3),(2,1,-6,2),
                     (2,2,12,3),(3,0,6,2),(3,1,2,1),(3,2,-6,2),(3,3,4,1)]:
        K[:,i-j,j:j+2*(n-1):2]+=c*ei/dx**p
    mult=xp.zeros_like(q)
    mult[:,ref]=2
    mult[:,2*ref]=1
    ratio=(d/5)*(h/13)*scale
    k=mult*(7300*ratio)[:,None]
    foundation=20*trib
    # Calibrate initial equivalent shortening per row to known clamp forces.
    # Solve all contact nodes in compression; reject opening at calibration.
    out=[]
    for retained in [1.,.3]:
        target=mult.copy()
        target[:,ref]*=62.16*retained
        target[:,2*ref]*=55.37*retained
        rhs=xp.zeros((len(rows),2*n))
        rhs[:,::2]=-target
        rhs[:,0]+=loads[0,0]
        rhs[:,1]=loads[0,1]-7.15*loads[0,0]
        A=K.copy()
        A[:,0,::2]+=foundation
        w0=linear(xp,A,rhs)[:,::2]
        for _ in range(20):
            A=K.copy()
            A[:,0,::2]+=foundation*(w0<0)
            nxt=linear(xp,A,rhs)[:,::2]
            if bool(xp.all((nxt<0)==(w0<0))):
                w0=nxt
                break
            w0=nxt
        else: raise ValueError('calibration lift')
        offset=target-k*w0
        for force,moment,shear in loads:
            w=w0
            for it in range(24):
                contact=w<0
                engaged=offset+k*w>0
                A=K.copy()
                A[:,0,::2]+=contact*foundation+engaged*k
                rhs[:,::2]=-offset*engaged
                rhs[:,0]+=force
                rhs[:,1]=moment-7.15*force
                u=linear(xp,A,rhs)
                v=u[:,::2]
                if bool(xp.all(((v<0)==contact)&((offset+k*v>0)==engaged))):break
                w=v
            else:raise ValueError('active set')
            T=xp.maximum(0,offset+k*v)
            C=xp.maximum(0,-v*foundation)
            if max(float(abs((T-C).sum(1)-force).max()),float(abs(((T-C)*q).sum(1)-moment).max()))>.001:
                raise ValueError('balance')
            # Rigid axial translation; tip bearing spring, friction omitted
            count=(T>0).sum(1)+(T[:,ref]>0).astype(float)
            kt=1000*ratio
            edge=20*6*2*r
            slip=xp.minimum(shear/(count*kt),(shear+edge*g)/(count*kt+edge))
            bolt=xp.maximum(T[:,ref]/2,T[:,2*ref])
            if force==loads[0,0] and float(abs(T-target).max())>1e-4:raise ValueError("preload")
            out.append(xp.stack([bolt,slip*kt,slip,abs(u[:,1])*180/np.pi,
                       (-20*v).max(1),v.max(1),area.sum(1),bolt/(d*h),edge*xp.maximum(0,slip-g)],1))
    ans=xp.stack(out,1)
    return ans if xp is np else xp.asnumpy(ans)

def xp_safe(v):
    # Zero baseline for unscored opening or edge reaction is permissible.
    return np.where(v==0,1.,v)

def rank(x):
    # equal importance of two clamp states; compare worst response over four loads
    v=x.reshape(len(x),2,5,9)[:,:,1:,:].max(2)
    return ((v/xp_safe(v[:1]))@np.array([.2,.1,.1,.2,.1,0,.1,.2,0])).mean(1)

def study():
    import cupy as cp
    rows=designs()
    # independent SciPy solve before searching
    probe=rows[::48]
    a=simulate(np,probe,5)
    b=simulate(cp,probe,5)
    np.testing.assert_allclose(a,b,rtol=2e-6,atol=1e-7)
    t=time.perf_counter()
    gpu=simulate(cp,rows,5)
    tg=time.perf_counter()-t
    t=time.perf_counter()
    cpu=simulate(np,rows,5)
    tc=time.perf_counter()-t
    np.testing.assert_allclose(cpu,gpu,rtol=2e-6,atol=1e-7)
    scores=rank(gpu)
    ids=np.argsort(scores)
    win=int(ids[0])
    pair=rows[[0,win]]
    results=dict(device=cp.cuda.runtime.getDeviceProperties(0)['name'].decode(),
        n=len(rows),cpu_s=tc,gpu_s=tg,max_diff=abs(cpu-gpu).max(),winner=win,
        geometry=rows[win].tolist(),score=scores[win],
        top5=ids[:5].tolist())
    for level in (5,10,20):
        result=simulate(cp,pair,level)
        np.testing.assert_allclose(result,simulate(np,pair,level),rtol=2e-5,atol=1e-6)
        results[str(level)]=result[:,[3,8],:].round(7).tolist()
    for gap in [0.02,0.05,0.10]:
        search=rows[(rows[:,5]==gap)].copy()
        comp=np.vstack((rows[:1],search))
        comp[0,5]=gap
        values=simulate(cp,comp,10)
        test=simulate(np,comp,10)
        np.testing.assert_allclose(values,test,rtol=2e-5,atol=1e-6)
        sc=rank(values)
        idx=int(sc.argmin())
        results['gap'+str(gap)]=dict(geometry=comp[idx].tolist(),score=sc[idx],shear=values[[0,idx],8,1].tolist())
    return results
