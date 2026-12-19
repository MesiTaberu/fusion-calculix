from src.thread_vv import curve, flank
import numpy as np


def test_flank():
    t = flank(96)
    a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
    assert np.isclose(-a[:, 2].sum(), np.pi * (5.5**2 - 3.9**2) * 10 / 3, rtol=0.001)
    f, p, w = curve(96)
    assert f[0] == 0 and np.all(np.diff(f) > 0) and p.min() >= 0
    assert np.all(curve(96, mu=0)[0] <= f)
    assert np.all(curve(96, gap=0.05)[0] <= f)
    np.testing.assert_allclose(f, curve(192)[0], rtol=0.001)
