"""Stress ranges from paired tensors. Never subtract von Mises magnitudes."""
from pathlib import Path
import numpy as np
import yaml
from .post import vm

steel=yaml.safe_load((Path(__file__).resolve().parents[1]/'config/dursteel.yaml').read_text())
sn=steel['sn']


def life(amplitude,k=None):
    k=steel['component']['nominal'] if k is None else k
    if k<=0: raise ValueError('strength factor')
    with np.errstate(divide='ignore'):
        return np.power(10.,sn['log10_C']-sn['exponent']*np.log10(np.asarray(amplitude)/k))


def metal(low,high):
    if low.shape!=high.shape or low.shape[-1]!=6: raise ValueError('paired 6-vectors required')
    avg=(low+high)/2
    mean=np.linalg.eigvalsh(avg[... ,[[0,3,4],[3,1,5],[4,5,2]]])[...,-1]
    amplitude=vm(high-low)/2
    denom=1-np.maximum(mean,0)/steel['ultimate']
    if np.any(denom<=0): raise ValueError('Goodman intercept exceeded')
    goodman=amplitude/denom
    return dict(mean=mean,amplitude=amplitude,stress_range=amplitude*2,
                goodman=goodman,life=life(goodman),peak=np.maximum(vm(low),vm(high)))


def rainflow(values):
    # Three-point stack, returning ranges, signed means and cycle weights.
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or not np.isfinite(x).all(): raise ValueError('history')
    if len(x)<2:return []
    x=x[np.r_[True,np.diff(x)!=0]]
    if len(x)<2:return []
    stack=[]
    rows=[]
    for v in x[np.r_[True,np.diff(x)[1:]*np.diff(x)[:-1]<0,True]]:
        stack.append(v)
        while len(stack)>=3:
            a,b,c=stack[-3:]
            if abs(b-a)>abs(c-b): break
            rows.append((abs(b-a),(a+b)/2,.5 if len(stack)==3 else 1.))
            if len(stack)==3:stack.pop(0)
            else:del stack[-3:-1]
    return rows+[(abs(a-b),(a+b)/2,.5) for a,b in zip(stack,stack[1:])]


def miner(counts,lives):
    n,N=np.broadcast_arrays(counts,lives)
    if np.any(n<0) or np.any(N<=0):raise ValueError('counts/lives')
    return (n/N).sum(axis=0)
