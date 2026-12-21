"""Discrete joint library + Winkler contact equilibrium search. SI-derived mm N MPa."""

import numpy as np, pandas as pd, json
from scipy.stats import qmc
from pathlib import Path
from math import comb
from .cad import baseline

out = Path("docs/results/d428")
out.mkdir(exist_ok=True, parents=True)


def decode(u):
    n = int(u[0] * 5) + 2
    D = 5 + int(u[1] > 0.5)
    t = [4.5, 5.0, 6.0][int(u[2] * 3)]
    ri = [5.0, 6.0, 6.5][int(u[3] * 3)]
    L = round(76 + u[4] * 36)
    R = round(24 + u[5] * 9)
    b = round(R * (0.55 + 0.45 * u[6]), 1)
    w = round(b * (0.6 + 0.4 * u[7]), 1)
    tip = round(8 + u[8] * 8, 1)
    shape = int(u[9] * 5)
    a = 20 + u[10] * 9
    end = min(L - 14, 52 + u[11] * 36)
    width = 10 + u[12] * 6
    xy = []
    # staggered, mirrored pairs, asymmetric, triangular/trapezoidal
    for i in range(n):
        row = i // 2
        if n == 2 and shape in (0, 2):
            x = a + (end - a) * i
            y = width * (1 - 2 * i) * 0.6
        else:
            x = a + (end - a) * row / max(1, (n - 1) // 2)
            y = (
                0
                if n % 2 and i == n - 1
                else width * (1 - 2 * (i % 2)) * (1 - row * u[13] * 0.2)
            )
        if shape != 1:
            x += (u[14 + 2 * i] - 0.5) * [6, 0, 14, 3, 6][shape]
            y += (u[15 + 2 * i] - 0.5) * [4, 0, 6, 2, 3][shape]
        if shape == 0:
            x += 5 * (i % 2)
        xy.append([round(2 * x) / 2, round(2 * y) / 2])
    return dict(
        profile=[L, R, b, w, tip],
        t=t,
        ri=ri,
        front=round(62 + u[26] * 43),
        rear=round(65 + u[27] * 50),
        diameter=D,
        xy=xy,
    )


def edges(spec):
    if "tip_radius" in spec:
        L, R, *_ = spec["profile"]
        a = spec["tip_radius"]
        u = np.linspace(0, np.pi / 2, 241)
        return np.r_[np.linspace(8, L - a, 301), L - a + a * np.sin(u), L], np.r_[
            np.full(301, R), R - a + a * np.cos(u), 0
        ]
    if "boundary" in spec:
        from automation.d429.search import outline

        return outline(spec)
    L, R, b, w, r = spec["profile"]
    t = np.linspace(0, 1, 121)
    return 8 + (L - 8) * (2 * t - t * t), sum(
        y * comb(5, i) * (1 - t) ** (5 - i) * t**i
        for i, y in enumerate([R, R, b, w, r, 0])
    )


def margin(spec):
    x, y = edges(spec)
    q = np.asarray(spec["xy"])
    D = spec["diameter"]
    space = np.linalg.norm(q[:, None] - q, axis=2) + np.eye(len(q)) * 500
    dist = np.hypot(x[:, None] - q[:, 0], y[:, None] - abs(q[:, 1])).min()
    # material left on the critical net transverse section
    net = 2 * y - 2 * np.sqrt(np.maximum(0, D * D - (x[:, None] - q[:, 0]) ** 2)).sum(1)
    zone = (x >= q[:, 0].min() - D) & (x <= q[:, 0].max() + D)
    return min(
        dist - D - 4,
        space.min() - (18 if D == 5 else 20),
        q[:, 0].min() - max(19, spec["ri"] / np.tan(np.deg2rad(40)) + D + spec["t"]),
        net[zone].min() - 10,
        min(spec["front"], spec["rear"]) - abs(q[:, 1]).max() - 35,
        spec["ri"] - spec["t"] + 0.01,
        30 - spec["t"] - 14 - 9,
    )


def candidates(n=8192):
    for i, seq in enumerate(
        [qmc.LatinHypercube(28, seed=428), qmc.Sobol(28, seed=429)]
    ):
        for u in seq.random(n):
            s = decode(u)
            if margin(s) >= 0:
                yield s, i


def response(s, upper=True):
    # 3 DOF face kinematics, compression-only bed, tension-only inserts
    x, y = edges(s)
    q = np.asarray(s["xy"])
    D = s["diameter"]
    t = s["t"]
    n = len(q)
    m = (x[:-1:4] + x[4::4]) / 2
    w = (y[:-1:4] + y[4::4]) / 2
    X = np.repeat(m, 8)
    Y = np.outer(w, np.linspace(-0.875, 0.875, 8)).ravel()
    A = np.stack([X * 0 + 1, X, Y], 1)
    H = np.c_[np.ones(n), q]
    K = np.repeat(20 * np.diff(x[::4]) * w / 4, 8)
    K[np.min(np.linalg.norm(A[:, None] - H, axis=2), axis=1) < D * 0.55] = 0
    k = 7300 * D / 5
    area = np.trapezoid(2 * y, x) + 16 * y[0] - n * np.pi * (D * 0.55) ** 2
    mass = (area * 2 + np.pi * (s["ri"] + t / 2) * 2 * y[0] * 0.5) * t * 7.85e-6

    def fit(mask, h):
        return (A.T * (K * mask)) @ A + (H.T * (k * h)) @ H

    def state(f):
        base = np.array([8.8, -67.0, 0]) if upper else np.array([1.0, 35.0, 0])
        init = np.full(n, 65 * f)
        b = base - H.T @ init
        v = np.linalg.solve(fit(1, 0), b)
        for _ in range(14):
            v2 = np.linalg.solve(fit(A @ v < 0, 0), b)
            if np.max(abs(v2 - v)) < 1e-9:
                break
            v = v2
        offset = init - k * (H @ v)
        scale = (360 / (450 - s["front"])) ** 0.6
        force = (
            np.array([37.0, -7539.0, -422.0])
            if upper
            else np.array([7.0, 1150.0, -125.0])
        ) * scale
        for _ in range(22):
            on = (offset + k * (H @ v)) > 0
            v2 = np.linalg.solve(fit(A @ v < 0, on), force - H.T @ (on * offset))
            if np.max(abs(v2 - v)) < 1e-9:
                break
            v = v2
        T = np.maximum(0, offset + k * (H @ v))
        C = K * np.minimum(0, A @ v)
        if max(abs(A.T @ C + H.T @ T - force)) > 0.01:
            raise ValueError("contact")
        live = q[T > 0]
        spread = np.sum((live - live.mean(0)) ** 2)
        V = (103 if upper else 54) * scale * (1 / len(live) + 0.20 / (1 + spread / 200))
        return [
            max(T),
            V,
            np.std(T) / (np.mean(T) + 1e-9),
            max(-20 * A @ v),
            abs(v[1])
            + abs(force[1])
            * s["profile"][0]
            / (205000 * (2 * y[0]) * t**3 / 12)
            * 0.25,
        ]

    a = state(1)
    b = state(0.3)
    net = 2 * y - 2 * np.sqrt(np.maximum(0, D**2 - (x[:, None] - q[:, 0]) ** 2)).sum(1)
    crit = x < q[:, 0].min() + D + 1
    stress = 6 * (7500 if upper else 2400) / (t * t * net[crit].min())
    return np.r_[
        0.3 * np.array(a) + 0.7 * np.array(b),
        stress,
        mass,
        n,
        1 / (1 + max(0, margin(s))),
        max(0, b[4] - a[4]),
    ]


keys = "T V cv pressure rotation sigma kg n tolerance loss".split()


def screen():
    designs = [baseline()["Upper"]]
    rows = []
    for i, (spec, source) in enumerate([(designs[0], -1), *candidates()]):
        try:
            u = response(spec)
            l = response(spec, False)
        except (ValueError, np.linalg.LinAlgError):
            continue
        if i:
            designs.append(spec)
        rows.append([len(designs) - 1, source, *u, *l])
    df = pd.DataFrame(
        rows, columns=["id", "seq"] + ["U" + k for k in keys] + ["L" + k for k in keys]
    )
    df.to_csv(out / "library.csv", index=False)
    Path(".femcache/specs.json").write_text(json.dumps(designs))
    print(df.groupby(["seq", "Un"]).size())


if __name__ == "__main__":
    screen()
