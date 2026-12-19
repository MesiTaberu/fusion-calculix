"""D425 radial bearing surrogate. mm, N, MPa, positive in compression."""

from pathlib import Path
import numpy as np
from scipy.stats import qmc
import pandas as pd
from src.wood import library, compliance, ORDER

OUT = Path("docs/results/wood_vv")
FORCES = {"LC04": 20.93734365, "LC11": 26.69073944, "LC05": 86.13055554}


def modulus(theta, mat="Rubber"):
    # arbitrary rotation in LR plane around T, unconfined normal loading
    m = library()[mat]
    s = compliance([m[k]["value"] for k in ORDER])
    c, t = np.cos(theta), np.sin(theta)
    v = np.stack([c * c, t * t, 0 * c, c * t, 0 * c, 0 * c],axis=-1)
    return 1 / np.einsum("...i,ij,...j->...", v, s, v)


def solve(F, angle=0.0, scale=1.0, strength=1.0, gap=0.0, slope=0.05, h=5.0, n=96):
    # Half cylinder under monotonic transverse displacement with slip, no friction.
    F, angle, scale, strength, gap, slope, h = [
        v[..., None]
        for v in np.broadcast_arrays(F, angle, scale, strength, gap, slope, h)
    ]
    if np.any(F <= 0) or np.any(slope <= 0):
        raise ValueError("Positive force and tangent required")
    a = (np.arange(n) + 0.5) * np.pi / n - np.pi / 2
    c = np.cos(a)
    area = 3.9 * 13 * np.pi / n
    k = scale * modulus(angle + a) / h
    y = strength / (np.cos(angle + a) ** 2 / 32 + np.sin(angle + a) ** 2 / 4.7)
    lo = 0 * F
    hi = (
        gap
        + 2 * F / (np.sum(k * slope * c * c, axis=-1, keepdims=True) * area)
        + gap * 2
    )
    for _ in range(45):
        u = (lo + hi) / 2
        trial = k * np.maximum(u * c - gap, 0)
        p = np.minimum(trial, y + slope * (trial - y))
        force = (p * c).sum(-1, keepdims=True) * area
        lo, hi = np.where(force < F, u, lo), np.where(force < F, hi, u)
    assert np.allclose(force, F, atol=1e-7)
    plast = np.maximum((trial - p) / k, 0)
    return dict(
        mm=u[..., 0],
        peak=p.max(-1),
        set_mm=plast.max(-1),
        balance_N=(force - F)[..., 0],
        elastic_Nmm=(0.5 * p * p / k).sum(-1) * area,
        plastic_Nmm=(0.5 * (p + y) * plast).sum(-1) * area,
    )


def main():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    OUT.mkdir(parents=True, exist_ok=True)
    samp = qmc.LatinHypercube(6, seed=425).random(1024)
    scale, sub, gap, slope, h, angle = qmc.scale(
        samp, [0.7, 0.6, 0, 0.02, 3, 0], [1.3, 1.4, 0.05, 0.15, 8, np.pi / 2]
    ).T
    df = pd.DataFrame(
        dict(scale=scale, strength=sub, gap=gap, slope=slope, h=h, angle=angle)
    )
    rows = []
    for case, f in FORCES.items():
        z = solve(f, angle, scale, sub, gap, slope, h)
        for k, v in z.items():
            df[case + "_" + k] = v
        for orient in [0, 90]:
            for n in [24, 48, 96, 192]:
                rows.append(
                    dict(
                        case=case,
                        angle=orient,
                        n=n,
                        **solve(f, np.radians(orient), n=n),
                    )
                )
    df.to_csv(OUT / "lhs.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT / "mesh.csv", index=False)
    print(df.filter(regex="LC05").quantile([0.05, 0.5, 0.95]).to_string())
    print(pd.DataFrame(rows).tail(1))
    fig, ax = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    f = np.linspace(0.01, 450, 300)
    for orient in [0, 90]:
        for g in [0, 0.05]:
            x = solve(f, np.radians(orient), gap=g)
            ax[0].plot(x["mm"], f, label=f"{orient} deg / {g} mm")
    ax[0].axhline(FORCES["LC05"], color="black", lw=0.9, ls="--")
    ax[0].legend(fontsize=8)
    ax[0].set(
        xlabel="Radial movement (mm)",
        ylabel="Force (N)",
        title="Rubberwood / grain angle & radial gap",
    )
    ax[1].scatter(gap * 1000, df.LC05_mm * 1000, c=angle, s=4)
    ax[1].set(
        xlabel="Equivalent radial gap (microns)",
        ylabel="Movement (microns)",
        title="LC05 / 1,024 scenarios",
    )
    fig.savefig(OUT / "bearing.png", dpi=180)


if __name__ == "__main__":
    main()
