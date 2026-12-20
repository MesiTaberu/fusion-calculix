import numpy as np
from src.durwood import CFG, lrt, peaks
from src.wood import axes


def test_tensor_rotation():
    for L in ([-.173648,0,.984808],[.173648,0,.984808]):
        q = axes(L)
        tension = 30*np.outer(q[0],q[0])
        global_stress = tension[[0,1,2,0,0,1],[0,1,2,1,2,2]]
        np.testing.assert_allclose(lrt(global_stress,q),[30,0,0,0,0,0],atol=1e-12)
        shear = np.array([0,0,0,0,2.,0])
        np.testing.assert_allclose(lrt(shear,np.eye(3)),shear)


def test_envelope():
    a = np.array([-3.,1.,-4.,-6.,0.,2.])
    b = np.array([2.,0.,-2.,1.,5.,-1.])
    np.testing.assert_allclose(peaks(a,b),[2.,1.,0.,3.,0.,4.,6.,5.,2.])
    rubber = CFG['Rubber']
    np.testing.assert_allclose(rubber['strengths'][:8],
                               np.minimum(rubber['GT1'][:8],rubber['RRIM600'][:8]))
