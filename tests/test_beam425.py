from src.beam425 import solve, mesh, theory, gci
import numpy as np


def test_distribution():
    nodes, e, w, a = mesh(2)
    assert np.isclose(sum(w.values()), 1)
    assert np.linalg.norm(sum(b * nodes[h - 1, :2] for h, b in w.items())) < 1e-8
    assert gci(1, 2, 1) is None
    assert gci(1, 0.25, 0.0625)[0] == 2
    x, y = solve(2, "C3D20R"), solve(2, "MPC")
    for k, r in zip(["ux", "uz"], theory()):
        assert abs(x[k] / r - 1) < 0.05
        assert abs(x[k] / y[k] - 1) < 1e-5
