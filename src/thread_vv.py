"""Monotonic pullout of rigid helical flank on directional wood foundation."""

from pathlib import Path
import numpy as np
import pandas as pd
from .wood import library, ORDER, compliance

OUT = Path("docs/results/thread_vv")
U = np.r_[np.linspace(0, 0.1, 21), 0.125, 0.15, 0.2, 0.3, 0.4, 0.6, 1.0]


def flank(n=64, pitch=3.0, pilot=7.8, rise=0.7):
    t = np.linspace(0, 2 * np.pi * 10 / pitch, round(n * 10 / pitch) + 1)
    a = pilot / 2
    q = np.array(
        [
            np.c_[
                r * np.cos(t),
                r * np.sin(t),
                1 + t * pitch / (2 * np.pi) + rise * (r - a) / (5.5 - a),
            ]
            for r in (a, 5.5)
        ]
    )
    return np.concatenate(
        [
            np.stack([q[0, :-1], q[0, 1:], q[1, :-1]], 1),
            np.stack([q[0, 1:], q[1, 1:], q[1, :-1]], 1),
        ]
    )


def curve(n=64, mu=0.25, depth=18.0, limit=6.0, E=1.0, gap=0.0, wood="Rubber", **kw):
    t = flank(n, **kw)
    a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
    w = np.linalg.norm(a, axis=1)
    v = a / w[:, None]
    c = -v[:, 2]
    assert min(c) > 0
    x, y, z = v.T
    q = np.c_[x * x, y * y, z * z, x * y, x * z, y * z]
    data = library()[wood]
    S = compliance([data[k]["value"] for k in ORDER])
    k = E / depth / np.sum((q @ S) * q, axis=1)
    pen = np.maximum(U[:, None] * c - gap, 0)
    trial = k * pen
    p = limit * np.tanh(trial / limit) + 0.03 * np.maximum(trial - limit, 0)
    s = np.sqrt(1 - c * c)
    tau = np.minimum(0.4 * k * pen * s / c, mu * p)
    return (p * c + tau * s) @ w, p, w


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    cases = [
        {},
        dict(mu=0.1, depth=25.0, limit=4.0, pitch=3.5, E=0.75, pilot=8.0),
        dict(mu=0.45, depth=12.0, limit=9.0, pitch=2.5, E=1.25, pilot=7.7),
    ]
    a, b, c = [curve(**d)[0] for d in cases]
    pd.DataFrame(dict(displacement_mm=U, force_N=a, soft_N=b, stiff_N=c)).to_csv(
        OUT / "curve.csv", index=False
    )
    print(a[:10], b[-1], c[-1])


if __name__ == "__main__":
    main()


def report():
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from scipy.stats import qmc
    import functools

    global library
    library = functools.lru_cache()(library)
    f = pd.read_csv(OUT / "curve.csv")
    ns = (16, 32, 64, 128, 256)
    records = []
    for n in ns:
        y, p, w = curve(n)
        records.append([n, len(w), sum(w), y[5], np.interp(187.31, y, U)])
    print(records)
    pd.DataFrame(
        records, columns=["n", "facets", "area_mm2", "F025_N", "u187_mm"]
    ).to_csv(OUT / "mesh.csv", index=False)
    bounds = dict(
        mu=(0.1, 0.45),
        depth=(12, 25),
        limit=(4, 9),
        pitch=(2.5, 3.5),
        E=(0.75, 1.25),
        pilot=(7.7, 8),
        gap=(0, 0.03),
        rise=(0.5, 0.9),
    )
    x = qmc.LatinHypercube(len(bounds), seed=425).random(256)
    df = pd.DataFrame(qmc.scale(x, *zip(*bounds.values())), columns=list(bounds))
    df["u187_mm"] = [
        np.interp(187.31, curve(**d)[0], U, right=np.nan) for d in df.to_dict("records")
    ]
    assert df.u187_mm.notna().all()
    df.to_csv(OUT / "lhs.csv", index=False)
    print(df.u187_mm.quantile([0.05, 0.5, 0.95]), df.corr(method="spearman").u187_mm)
    fig = plt.figure(figsize=(10, 4.6), layout="constrained")
    ax = fig.add_subplot(121, projection="3d")
    t = flank()
    y, p, w = curve()
    col = Poly3DCollection(
        t, array=p[5], cmap="viridis", linewidths=0.08, edgecolors="#315060"
    )
    ax.add_collection3d(col)
    ax.auto_scale_xyz([-6, 6], [-6, 6], [0, 13])
    ax.set_title("D425   /   Loaded flank at 0.025 mm")
    ax.set_zlabel("Depth [mm]")
    ax.invert_zaxis()
    fig.colorbar(col, ax=ax, shrink=0.5, label="MPa")
    ax = fig.add_subplot(122)
    for k in f.columns[1:]:
        ax.plot(U[:24], f[k][:24], label=k)
    ax.axhline(187.31, color="grey", ls="--", label="LC05 187 N")
    ax.set(
        xlabel="Withdrawal [mm]",
        ylabel="Force [N]",
        title="Rubberwood   /   Assumed scenarios",
    )
    ax.legend()
    ax.grid(alpha=0.2)
    fig.savefig(OUT / "thread.png", dpi=160)


if __name__ == "__main__":
    report()
