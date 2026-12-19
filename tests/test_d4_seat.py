from src.d4_seat import model
import numpy as np

def test_seat():
    f=model(3,8.5)
    r,d=f(100,0,1e6)
    assert d.groupby('depth').pressure.std().max()<1e-6
    assert abs(r['shaft_moment'])<1e-6
    for sh in [40,-40]:
        r,d=f(100,sh,1e6)
        assert min(d.pressure)==0 and r['force_err']<1e-6
        if sh>0: p=d.pressure.to_numpy().reshape(16,-1)
        else: np.testing.assert_allclose(d.pressure.to_numpy().reshape(16,-1),p[::-1],atol=1e-7)
    r,d=f(200,80,1e6)
    np.testing.assert_allclose(d.pressure,2*p.ravel(),atol=1e-7)
