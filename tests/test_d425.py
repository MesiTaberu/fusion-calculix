import numpy as np
from src.d425_local import local


def test_insert():
    for wood in ["Oak", "Rubber"]:
        k, A, p = local(wood, 9, 12)
        assert min(k) > 0 and np.isfinite(A).all()
        assert all((p == j).any() for j in range(3))
        # Reflection through the L-T plane preserves elastic energy.
        for v in ([20, 30, 100], [-20, 30, 100]):
            s = A @ v
            reflected = A @ (np.array(v) * [1, -1, 1])
            for j in range(3):
                assert np.isclose(
                    np.sum(s[p == j] ** 2), np.sum(reflected[p == j] ** 2)
                )
