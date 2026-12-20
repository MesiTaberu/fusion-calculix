"""D425 paired stress tensors, MPa. CPU reference and CUDA replay."""
import hashlib, json, time, statistics, sys
from pathlib import Path
import numpy as np

DIGEST = '9c753ea899d307ee8c87fb7fd07df8b256d69187e046b9c8aebabef441f6d445'


def evaluate(xp, low, high, cycles, params):
    ultimate, k, intercept, exponent = params
    # Largest eigenvalue of a real symmetric 3x3 tensor via trace and determinant
    a,b,c,d,e,f = xp.moveaxis((low+high)*0.5, -1, 0)
    q = (a+b+c)/3
    a,b,c = a-q,b-q,c-q
    p = xp.sqrt((a*a+b*b+c*c+2*(d*d+e*e+f*f))/6)
    det = a*b*c+2*d*e*f-a*f*f-b*e*e-c*d*d
    r = det/(2*xp.where(p>0,p,1)**3)
    mean = q+2*p*xp.cos(xp.arccos(xp.clip(r,-1,1))/3)
    a,b,c,d,e,f = xp.moveaxis(high-low, -1, 0)
    amp = xp.sqrt(((a-b)**2+(a-c)**2+(b-c)**2)/2+3*(d*d+e*e+f*f))/2
    den = 1-xp.maximum(mean,0)/ultimate
    if bool(xp.any(den<=0)):
        raise ValueError('Goodman limit')
    g = amp/den
    return g, ((g/k)**exponent*10.**(-intercept)*cycles[:,None,None]).sum(0)


def benchmark(path, cuda=True):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('Unexpected input revision')
    with np.load(path) as data:
        args = [data[key].astype('float64') for key in ('low','high','cycles')]
        params = data['params'].tolist()
        expected = data['expected'],data['damage']
    results = dict(input_sha256=DIGEST, points=expected[0].size, numpy=np.__version__)
    for label in (['cpu','gpu'] if cuda else ['cpu']):
        if label=='gpu':
            import cupy as xp
            results.update(device=xp.cuda.runtime.getDeviceProperties(0)['name'].decode(),
                           cupy=xp.__version__, cuda=xp.cuda.runtime.runtimeGetVersion())
        else:
            xp=np
        times=[]
        for _ in range(6):
            start=time.perf_counter()
            values=evaluate(xp, *(xp.asarray(a) for a in args), params)
            if label=='gpu':
                values=tuple(xp.asnumpy(v) for v in values)
            times.append(time.perf_counter()-start)
            for v,ref in zip(values,expected):
                np.testing.assert_allclose(v,ref,rtol=1e-8,atol=1e-22,equal_nan=False)
        results[label]=dict(first=times[0],seconds=statistics.median(times[1:]),
                            max_damage=float(values[1].max()),
                            max_error_MPa=float(np.max(abs(values[0]-expected[0]))))
    return results


if __name__=='__main__':
    print(json.dumps(benchmark(sys.argv[1], '--cpu' not in sys.argv)))
