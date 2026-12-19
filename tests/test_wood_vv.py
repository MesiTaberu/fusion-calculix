import numpy as np
from src.wood_bearing_vv import modulus, solve


def test_projection_and_balance():
    assert np.allclose(modulus(np.array([0, np.pi / 2])), [9070, 2324])
    z = solve(86)
    assert abs(z["balance_N"]) < 1e-6
    assert np.isclose(z["elastic_Nmm"], 0.5 * 86 * z["mm"])


def test_yield_and_monotonicity():
    f = np.array([80, 200, 500])
    z = solve(f, np.pi / 2)
    assert np.all(np.diff(z["mm"]) > 0)
    assert z["set_mm"][-1] > 0
    assert z["plastic_Nmm"][-1] > 0
    assert np.all(solve(f, np.pi / 2, gap=0.05)["mm"] > z["mm"])
