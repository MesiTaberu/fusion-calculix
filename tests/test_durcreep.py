import pytest
from src.durcreep import state, cfg


@pytest.mark.parametrize("name", list(cfg['scenarios']))
def test_effective_modulus(name):
    assert state(0,name) == pytest.approx([1,1])
    q = cfg['scenarios'][name]
    E,r = state(3650,name)
    assert 1/E == pytest.approx(1+q['visco']+q['ms'])
    assert r == pytest.approx(q['shortening_10y'])
    vals = [state(d,name) for d in cfg["days"]]
    for old,new in zip(vals,vals[1:]):
        assert 0 < new[0] < old[0] and 0 < new[1] < old[1]
