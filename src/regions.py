"""Consistent traction integration on affine quadratic top faces."""

import numpy as np


def region(x, t, item):
    from matplotlib.tri import Triangulation
    from scipy.spatial import ConvexHull

    n = item.get("samples", 48)
    if "polygon" in item:
        p = np.asarray(item["polygon"], float)
        hull = ConvexHull(p)
        if len(hull.vertices) != len(p):
            raise ValueError("split nonconvex footprint into convex parts")
        p = p[hull.vertices]
        pts = []
        weights = []
        # exact constant, first and second moments in each fan triangle
        a, b = np.polynomial.legendre.leggauss(n)
        a = (a + 1) / 2
        b = b / 2
        for j in range(1, len(p) - 1):
            v, w = p[[j, j + 1]] - p[0]
            pts.append(
                p[0]
                + a[:, None, None] * v
                + (1 - a[:, None, None]) * a[None, :, None] * w
            )
            weights.append(abs(np.linalg.det([v, w])) * ((1 - a) * b)[:, None] * b)
        q = np.vstack(pts).reshape(-1, 2)
        wt = np.ravel(weights)
    else:
        r = item["diameter"] / 2
        th = np.arange(4 * n) * np.pi / (2 * n)
        radial = np.sqrt((np.arange(n) + 0.5) / n) * r
        q = item["xy"] + (
            radial[:, None, None] * np.column_stack([np.cos(th), np.sin(th)])
        ).reshape(-1, 2)
        wt = np.full(len(q), np.pi * r * r / len(q))
    ids, local = np.unique(t[:, :3], return_inverse=True)
    tri = Triangulation(*x[ids, :2].T, triangles=local.reshape(-1, 3))
    it = tri.get_trifinder()(*q.T)
    if min(it) < 0:
        raise ValueError("load outside top surface")
    a = x[t[it, :3], :2]
    bc = np.linalg.solve(
        (a[:, 1:] - a[:, :1]).transpose(0, 2, 1), (q - a[:, 0])[..., None]
    )[:, :, 0]
    l = np.column_stack([1 - bc.sum(1), bc])
    N = np.column_stack([l * (2 * l - 1), 4 * l * np.roll(l, -1, axis=1)])
    w = np.bincount(t[it].ravel(), weights=(wt[:, None] * N).ravel(), minlength=len(x))
    if not np.isclose(w.sum(), wt.sum()) or not np.allclose(
        w @ x[:, :2], wt @ q, atol=1e-6
    ):
        raise ValueError("moment loss")
    return w / w.sum(), wt.sum()
