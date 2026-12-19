from src.thread_solid425 import solve, mesh
import numpy as np


def test_thread():
    x, e, l, w = mesh(12)
    assert (
        np.isclose(sum(w.values()), 1.0)
        and np.linalg.norm(sum(x[i] * t for i, t in w.items())) < 1e-9
    )
    assert len(set(e[:l].ravel()) & set(e[l:].ravel())) == 12 * 27
    assert 0.0025 < solve(12)["pull_mm"] < 0.0028
