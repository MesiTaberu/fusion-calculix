import json
import numpy as np
import pytest
from src.d425_nl import spring,ROOT
from fusion_addin import ci_io

def test_curve_branch():
    x=np.array([0,.01,.01,-.01])
    k=spring(x,np.array([True, True, False, True]),'force_N')
    assert k[0]>k[1]>2000 and k[2]==k[3]==2000
    with pytest.raises(ValueError):spring(x+2,np.ones(4,dtype=bool),'force_N')

def test_step_parts():
    p=ci_io.inventory(ROOT,'d425')
    a=json.loads((ROOT/'variants/d425/assembly.json').read_text())
    assert len(a)==108 and len(p)==12
    bodies=list(a.values())[::-1]
    assert ci_io.compatible(p,ci_io.map_d425(p,bodies,a))
    bodies[-1]=bodies[0]
    assert not ci_io.map_d425(p,bodies,a)

def test_slack():
    x=np.array([-.01,.01])
    assert spring(x,np.array([True, True]),'tension')[0]<1.e-4
