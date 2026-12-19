"""Nominal bend vertex from manifest bounds and actual bracket inner face."""

import numpy as np


def interfaces(x, e, p, names, geo):
    t = geo["plate"]["t"]
    L = geo["plate"]["L"]
    coords = {str(n): x[np.unique(e[p == i])] for i, n in enumerate(names)}
    zs = [coords["Oak"][:, 2].min(), coords["Bottom"][:, 2].max()]
    for i in [2, 3]:
        for j, z, d in [(0, zs[0], -1), (1, zs[1], 1)]:
            yield i, j, np.array([0.0, 0.0, d]), np.array([0.0, 0.0, z]), None
    for i, n in enumerate(names):
        if not n.startswith(("Upper", "Lower")):
            continue
        s = 1 if n[5] == "R" else -1
        up = n.startswith("Upper")
        d = -1 if up else 1
        j = 0 if up else 1
        a = np.deg2rad(geo.get("tilt_deg", 10))
        X = coords[n]
        z = zs[j]
        y = (X[:, 1].min() + X[:, 1].max()) / 2
        bend = (X[:, 0] * s).min() + L
        if "vertices" in geo["plate"]:
            bend = geo["plate"]["vertices"][0 if up else 1]
        origin = np.array([s * bend, y, z])
        if (
            "inner_R" not in geo["plate"]
            and np.min(np.linalg.norm(X[:, [0, 2]] - origin[[0, 2]], axis=1)) > 1e-4
        ):
            raise ValueError("Bend vertex absent: " + n)
        N = np.array([0, 0, d])
        M = np.array([-s * np.cos(a), 0, np.sin(a)])
        yield i, j, N, origin - t * N, np.array([-s, 0, 0])
        yield (
            i,
            2 if s < 0 else 3,
            M,
            origin - t * M,
            d * np.array([s * np.sin(a), 0, np.cos(a)]),
        )
