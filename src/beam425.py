"""M5 smooth shank benchmark, N mm MPa."""

from pathlib import Path
import numpy as np
from .solve import run
from .post import dat
from .distribution import equation
import pandas as pd
from itertools import product
from collections import defaultdict

E, NU, L, R, FX, FZ = 205000.0, 0.30, 10.0, 2.5, 86.13, 187.31
OUT = Path("docs/results/beam425")


def section(q):
    x, y = q
    return (
        np.array(
            [
                -(1 - x) * (1 - y) * (1 + x + y),
                -(1 + x) * (1 - y) * (1 - x + y),
                -(1 + x) * (1 + y) * (1 - x - y),
                -(1 - x) * (1 + y) * (1 + x - y),
                2 * (1 - x * x) * (1 - y),
                2 * (1 + x) * (1 - y * y),
                2 * (1 - x * x) * (1 + y),
                2 * (1 - x) * (1 - y * y),
            ]
        )
        / 4
    )


def mesh(n):
    ids = {}
    nodes = []
    cells = []
    weights = defaultdict(float)

    def node(i, j, k):
        if (i, j, k) not in ids:
            a, b = i / n - 1, j / n - 1
            nodes.append(
                [
                    R * a * np.sqrt(1 - b * b / 2),
                    R * b * np.sqrt(1 - a * a / 2),
                    k * L / (4 * n),
                ]
            )
            ids[i, j, k] = len(nodes)
        return ids[i, j, k]

    q, w = np.polynomial.legendre.leggauss(4)
    corner = [(0, 0), (2, 0), (2, 2), (0, 2)]
    mid = [(1, 0), (2, 1), (1, 2), (0, 1)]
    for i, j, k in product(range(n), range(n), range(2 * n)):
        e = [
            node(2 * i + a, 2 * j + b, 2 * k + c)
            for c, ab in [(0, corner), (2, corner), (0, mid), (2, mid), (1, corner)]
            for a, b in ab
        ]
        cells.append(e)
        if k != 2 * n - 1:
            continue
        face = e[4:8] + e[12:16]
        v = np.array([nodes[h - 1][:2] for h in face])
        for x, wx in zip(q, w):
            for y, wy in zip(q, w):
                jac = (
                    np.stack(
                        [
                            section([x + 1j * 1e-20, y]).imag,
                            section([x, y + 1j * 1e-20]).imag,
                        ]
                    )
                    @ v
                    / 1e-20
                )
                assert np.linalg.det(jac) > 0
                for h, b in zip(face, section([x, y])):
                    weights[h] += wx * wy * b * np.linalg.det(jac)
    area = sum(weights.values())
    return np.array(nodes), cells, {h: t / area for h, t in weights.items()}, area


def solve(n, kind):
    beam = kind.startswith("B32R")
    if beam:
        nodes = np.c_[np.zeros((2 * n + 1, 2)), np.linspace(0, L, 2 * n + 1)]
        e = [[2 * i + 1, 2 * i + 2, 2 * i + 3] for i in range(n)]
        W = {len(nodes): 1}
        area = np.pi * R**2
    else:
        nodes, e, W, area = mesh(n)
    rows = ["*NODE,NSET=N"] + [
        f"{i},{a:.11g},{b:.11g},{c:.11g}" for i, (a, b, c) in enumerate(nodes, 1)
    ]
    ref = len(nodes) + 1
    if kind == "MPC":
        rows.append(f"{ref},0.,0.,{L}")
    rows.append("*ELEMENT,TYPE=" + ("B32R" if beam else "C3D20R") + ",ELSET=B")
    for i, v in enumerate(e, 1):
        rows.append(",".join(map(str, [i] + v[:14])) + ("," if len(v) > 14 else ""))
        if len(v) > 14:
            rows.append(",".join(map(str, v[14:])))
    rows += ["*MATERIAL,NAME=S", "*ELASTIC", f"{E},{NU}"]
    if beam:
        rows += ["*BEAM SECTION,SECTION=CIRC,ELSET=B,MATERIAL=S", "5.,5.", "1.,0.,0."]
    else:
        rows += ["*SOLID SECTION,ELSET=B,MATERIAL=S"]
    if kind == "MPC":
        equation(rows, ref - 1, np.array(list(W)) - 1, list(W.values()))
    rows += ["*BOUNDARY"] + [
        f"{i+1},1,{6 if beam else 3}" for i in np.where(nodes[:, 2] == 0)[0]
    ]
    if kind == "B32R":
        rows.append(f"{len(nodes)},6,6")
    rows += ["*STEP", "*STATIC", "*CLOAD"]
    for h, b in ({ref: 1} if kind == "MPC" else W).items():
        rows += [f"{h},1,{FX*b:.12g}", f"{h},3,{FZ*b:.12g}"]
    rows += ["*NODE FILE", "U", "*NODE PRINT,NSET=N", "U", "*END STEP"]
    root = Path(".femcache/beam425") / f"{kind}_{n}"
    root.mkdir(parents=True, exist_ok=True)
    (root / "main.inp").write_text("\n".join(rows) + "\n")
    run(root)
    u = {int(t[0]): t[1:] for t in next(dat(root / "main.dat"))}
    x, y, z = sum(b * u[h] for h, b in W.items())
    return dict(kind=kind, n=n, ux=x, uz=z, uy=y, area=area)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    d = []
    for kind in ["B32R_free", "B32R", "C3D20R", "MPC"]:
        for n in [2, 4, 8]:
            d.append(solve(n, kind))
            print(d[-1])
            pd.DataFrame(d).to_csv(OUT / "results.csv", index=False)


def gci(a, b, c):
    if (a - b) * (b - c) <= 0 or abs(a - b) <= abs(b - c):
        return None
    p = np.log2((a - b) / (b - c))
    exact = c + (c - b) / (2**p - 1)
    return p, exact, 125 * abs(exact / c - 1)


def theory():
    A = np.pi * R**2
    I = A * R**2 / 4
    k = 6 * (1 + NU) / (7 + 6 * NU)
    return FX * (L**3 / (3 * E * I) + L * 2 * (1 + NU) / (k * E * A)), FZ * L / (E * A)


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    df = pd.DataFrame(d)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for ax, key, ref in zip(axes, ["ux", "uz"], theory()):
        ax.axhline(1000 * ref, color="gray", ls="--", label="Theory")
        for kind, q in df.groupby("kind"):
            ax.plot(q.n, q[key] * 1000, "x--" if kind == "MPC" else "o-", label=kind)
            print(kind, key, ref, gci(*q[key]))
        ax.set(xticks=[2, 4, 8], ylabel=key + " [µm]", xlabel="Refinement n")
    axes[0].legend()
    fig.savefig(OUT / "beam.png", dpi=150)
