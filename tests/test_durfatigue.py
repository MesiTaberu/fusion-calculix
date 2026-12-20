import numpy as np
import pytest
from src.fatigue import metal,life,sn,rainflow,miner
from src.durability import cfg


def test_tensor():
    x=np.array([60.,0.,0.,0.,0.,0.])
    assert metal(-x,x)['amplitude']==60
    assert metal(0*x,x)['goodman']==pytest.approx(30/(1-30/400))
    assert metal(-x,0*x)['goodman']==30
    t=np.array([0.,0.,0.,40.,0.,0.])
    assert metal(-t,t)['amplitude']==pytest.approx(np.sqrt(3)*40)
    assert np.isinf(metal(t,t)['life'])


def test_experimental_regression():
    a,N=np.array(sn['check_points']).T
    assert np.max(abs(life(a,1.)/N-1))<.25


def test_rainflow():
    assert rainflow([1,1,1])==[]
    assert sum(t[2] for t in rainflow([0,2,2,0,2,0]))==2
    nested=rainflow([0,5,2,3,0])
    assert (1.,2.5,1.) in nested
    assert sum(r*n for r,m,n in nested)==6
    assert miner([5,50],[10,100])==1
    assert not any('corner' in tag for tag in cfg['daily'])
    with pytest.raises(ValueError):rainflow([0,np.nan])
