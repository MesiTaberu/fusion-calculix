"""3D bonded helical insert with conforming wood and insert volumes."""

from pathlib import Path
import numpy as np
import pandas as pd
from .post import dat
from .solve import run
from .wood import library, ORDER
from itertools import product
import json

OUT = Path("docs/results/thread_solid425")
F = 187.31


def mesh(n, amplitude=1.6, R=9.0):
    m = 13 * n // 6
    b = n // 6
    a = b + 1
    xyz = []
    e = []
    w = {}

    def num(i, j, k):
        return (k * n + j % n) * (a + b + 1) + i

    for k, j in product(range(m + 1), range(n)):
        z = 13 * k / m
        t = 2 * np.pi * j / n
        h = max(0, 1 - abs(((z - 3 * j / n + 1.5) % 3) - 1.5) / 0.75)
        d = 3.9 + amplitude * h * np.clip(min(z - 1, 12 - z), 0, 1)
        for i in range(a + b + 1):
            r = 2.5 + i / b * (d - 2.5) if i <= b else d + (i - b) / a * (R - d)
            xyz.append([r * np.cos(t), r * np.sin(t), z])
            if k == 0 and i <= b:
                w[num(i, j, k)] = r * (0.5 if i in (0, b) else 1)
    for i, j, k in product(range(a + b), range(n), range(m)):
        e.append(
            [
                num(i + di, j + dj, k + dk)
                for dk in (0, 1)
                for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))
            ]
        )
    return (
        np.array(xyz),
        np.array(e),
        n * m * b,
        {h: t / sum(w.values()) for h, t in w.items()},
    )


def solve(n, amplitude=1.6, R=9.0):
    x, e, l, w = mesh(n, amplitude, R)
    rows = ["*NODE,NSET=N"] + [
        f"{i},{a:.11g},{b:.11g},{c:.11g}" for i, (a, b, c) in enumerate(x, 1)
    ]
    for i, v in enumerate(e):
        if i in (0, l):
            rows.append("*ELEMENT,TYPE=C3D8,ELSET=" + ("INSERT" if not i else "WOOD"))
        rows.append(",".join(map(str, [i + 1] + list(v + 1))))
    data = library()["Rubber"]
    values = [str(data[k]["value"]) for k in ORDER]
    rows += [
        "*MATERIAL,NAME=ZINC",
        "*ELASTIC",
        "85000.,0.30",
        "*MATERIAL,NAME=RUB",
        "*ELASTIC,TYPE=ENGINEERING CONSTANTS",
        ",".join(values[:8]),
        values[8],
        "*ORIENTATION,NAME=G",
        "1.,0.,0.,0.,1.,0.",
        "*SOLID SECTION,ELSET=WOOD,MATERIAL=RUB,ORIENTATION=G",
        "*SOLID SECTION,ELSET=INSERT,MATERIAL=ZINC",
        "*BOUNDARY",
    ]
    fix = np.isclose(np.linalg.norm(x[:, :2], axis=1), R)
    rows += [f"{i+1},1,3" for i in np.where(fix)[0]]
    rows += ["*STEP", "*STATIC", "*CLOAD"] + [
        f"{i+1},3,{-F*t:.12g}" for i, t in w.items()
    ]
    rows += ["*NODE FILE", "U", "*NODE PRINT,NSET=N", "U,RF", "*END STEP"]
    root = Path(".femcache/thread_solid425") / f"{n}_{amplitude}_{R}"
    root.mkdir(exist_ok=True, parents=True)
    (root / "main.inp").write_text("\n".join(rows) + "\n")
    run(root)
    u, r = dat(root / "main.dat")
    assert np.array_equal(u[:, 0], np.arange(1, len(x) + 1))
    f = r[fix, 1:]
    residual = np.linalg.norm(f.sum(0) - [0, 0, F])
    moment = np.linalg.norm(np.cross(x[fix], f).sum(0))
    assert residual < 1.0e-3 and moment < 1.0e-2
    d = -sum(u[i, 3] * t for i, t in w.items())
    info = json.loads((root / "done.json").read_text())
    return dict(
        n=n,
        R=R,
        amplitude=amplitude,
        nodes=len(x),
        cells=len(e),
        pull_mm=d,
        stiffness=F / d,
        force_error_N=residual,
        moment_error_Nmm=moment,
        peak_MiB=info["peakRSS"] / 2**20,
        seconds=info["seconds"],
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for t in [(12,), (18,), (24,), (18, 0.0), (18, 1.6, 12.0)]:
        rows.append(solve(*t))
        print(rows[-1])
        pd.DataFrame(rows).to_csv(OUT / "results.csv", index=False)
    import matplotlib.pyplot as plt

    n = 24
    x, e, l, w = mesh(n)
    fig = plt.figure(figsize=(9, 4), layout="constrained")
    ax = fig.add_subplot(121, projection="3d")
    face = x.reshape(-1, n, 10, 3)[:, :, 4]
    face = np.concatenate([face, face[:, :1]], axis=1)
    ax.plot_surface(
        *face.transpose(2, 0, 1),
        color="#4ba7c8",
        linewidth=0.3,
        edgecolor="#255e78",
        rcount=60,
    )
    ax.set(title="Helical interface   /   mm", zlim=(13, 0))
    ax = fig.add_subplot(122)
    ax.barh(
        ["n12", "n18", "n24", "n18 smooth", "n18 R12"],
        [v["pull_mm"] * 1000 for v in rows],
        color=["#20648c"] * 3 + ["#cd6e33"] * 2,
    )
    ax.set(xlabel="Mean pull displacement [µm]", title="Bonded  /  187.31 N")
    fig.savefig(OUT / "solid.png", dpi=160)
