import pandas as pd
import numpy as np
import pytest
from src.durjoint import demand, damage, compare


def test_reference_and_scaling():
    assert damage(50,2e6)==1
    assert damage(25,2e6)==.125
    assert demand(-42,0,0)==pytest.approx(42/14.2, rel=.002)


def test_reversal():
    a=pd.DataFrame([dict(label="UpperRFront_SideR",row=0,x=0,y=0,z=0,
                         axial=100,shear=5,tx=0,ty=5,tz=0)])
    b=a.assign(ty=-5,axial=80)
    q=compare(a,b,'a')
    assert np.allclose(q.Va_N,5) and np.allclose(q.Ta_N,10)
    assert q.range_MPa.is_monotonic_increasing
    with pytest.raises(ValueError):
        compare(a,b.assign(x=1),'b')
