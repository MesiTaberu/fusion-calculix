import numpy as np
from scripts.d426 import designs,simulate,rank

def test_clamp_and_clearance():
    x=designs()
    assert len(x)==864
    for gap in [0.,.02,.05,.1]:
        pair=x[[0,541]].copy()
        pair[:,5]=gap
        m=simulate(np,pair,5)
        np.testing.assert_allclose(m[:,[0,5],0],[[62.16,18.648]]*2,atol=1e-5)
        assert np.isfinite(rank(m)).all()
        np.testing.assert_allclose(rank(m)[0],1.)
        assert (m[:,:,8]>=0).all()
        if gap>=.05: assert not m[:,:,8].any()

def test_refinement():
    x=designs()
    assert all(rank(simulate(np,x,n)).argmin()==541 for n in (5,10))
