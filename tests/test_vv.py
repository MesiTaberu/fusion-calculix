import numpy as np
import pandas as pd
from src.regions import region
from src.distribution import fit
from src.calibrate import fit as identify
from src.wood import compliance
import yaml
from pathlib import Path


def test_rigid_work():
    x = np.array([[i, j, 0.0] for i in range(5) for j in range(5)])
    c = np.array([1.2, 2.1, 0])
    ids, w = fit(x, np.ones(len(x)), c, 1.5)
    f = np.array([5.0, 9.0, 10.0])
    u = np.random.default_rng(10).normal(size=x.shape)[ids]
    assert np.allclose(w @ x[ids], c)
    assert np.isclose(f @ (w @ u), np.sum(u * w[:, None] * f))
    assert np.allclose(np.cross(x[ids], w[:, None] * f).sum(0), np.cross(c, f))


def test_region():
    x = np.array(
        [[0, 0, 0], [10, 0, 0], [0, 10, 0], [5, 0, 0], [5, 5, 0], [0, 5, 0]], float
    )
    for c, a in [
        (dict(polygon=[[1, 1], [3, 1], [3, 3], [1, 3]]), 4),
        (dict(diameter=2, xy=[2, 2]), np.pi),
    ]:
        w, A = region(x, np.arange(6)[None, :], c)
        assert np.isclose(A, a) and np.allclose(w @ x, [2, 2, 0])


def test_alternate():
    compliance(
        yaml.safe_load(Path("config/rubber_nadir.yaml").read_text(encoding="utf8"))[
            "engineering"
        ]
    )
    a = pd.DataFrame(
        dict(
            test="pullout",
            specimen=["a", "a", "a", "b"],
            split=["cal"] * 3 + ["val"],
            load_N=[10, 20, 30, 25],
            response=[0.01, 0.02, 0.03, 0.025],
            u_load_N=0.1,
            u_response=0.001,
            span_mm=1,
            width_mm=1,
            height_mm=1,
            arm_mm=1,
        )
    )
    assert np.isclose(identify(a).estimate[0], 1000)
