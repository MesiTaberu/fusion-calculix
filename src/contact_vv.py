"""D425 flat steel/wood contact coupon."""

from pathlib import Path
import numpy as np
from .solve import run

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".femcache" / "contact_vv"
OUT = ROOT / "docs/results/contact_vv"


def deck(method="MORTAR", nl=False, n=2, gap=0.002, mu=0.3, K=50000):
    a = ["*HEADING", "D425 coupon", "*NODE"]
    surfaces = []
    for j, (z, h, name, E, rho) in enumerate(
        [(-6, 6, "WOOD", 1000, 5.95e-10), (gap, 6, "PLATE", 205000, 7.85e-9)]
    ):

        def node(i, b, c):
            return 1 + i + (n + 1) * (b + (n + 1) * (c + 3 * j))

        for k in range(3):
            for b in range(n + 1):
                for i in range(n + 1):
                    a.append(f"{node(i,b,k)},{10*i/n},{10*b/n},{z+h*k/2}")
        surfaces.append([node(i, b, j * 2) for i in range(n + 1) for b in range(n + 1)])
    for j, (name, E, rho) in enumerate(
        [("WOOD", 1000, 5.95e-10), ("PLATE", 205000, 7.85e-9)]
    ):
        a += ["*ELEMENT,TYPE=C3D8,ELSET=" + name]
        for k in range(2):
            for b in range(n):
                for i in range(n):
                    a.append(
                        ",".join(
                            map(
                                str,
                                [1 + i + n * (b + n * (k + 2 * j))]
                                + [
                                    node(i + ii, b + bb, c)
                                    for c in [k, k + 1]
                                    for ii, bb in [(0, 0), (1, 0), (1, 1), (0, 1)]
                                ],
                            )
                        )
                    )
        a += [
            "*MATERIAL,NAME=" + name,
            "*ELASTIC",
            f"{E},0.3",
            "*DENSITY",
            str(rho),
            f"*SOLID SECTION,ELSET={name},MATERIAL={name}",
            "*SURFACE,NAME=FACE" + name,
        ]
        a += [f"{i+1+n*n*(1+j)},S{2-j}" for i in range(n * n)]
    for name, s in zip(["BASE", "HEAD"], surfaces):
        a += ["*NSET,NSET=" + name] + list(map(str, s))
    a += [
        "*SURFACE INTERACTION,NAME=PAIR",
        "*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR",
        str(K),
    ]
    if mu:
        a += ["*FRICTION", f"{mu},5000."]
    a += [
        f"*CONTACT PAIR,INTERACTION=PAIR,TYPE={method}",
        "FACEPLATE,FACEWOOD",
        "*BOUNDARY",
        "BASE,1,3",
        "HEAD,2,2",
    ]
    for stage, dx in enumerate([0, 0, 0, 0.02, 0]):
        a += [
            "*STEP,INC=100" + (",NLGEOM" if nl else ""),
            "*STATIC",
            "0.3,1.,1.e-6,0.3" if stage == 0 else "0.25,1.,1.e-6,0.25",
            "*BOUNDARY",
            f"HEAD,1,1,{dx}",
            f"HEAD,3,3,{-gap-.006}",
        ]
        if stage == 2:
            a += ["*DLOAD", "PLATE,GRAV,9810.,0.,0.,-1.", "WOOD,GRAV,9810.,0.,0.,-1."]
        a += [
            "*NODE PRINT,NSET=HEAD,TOTALS=ONLY",
            "RF",
            "*NODE PRINT,NSET=BASE,TOTALS=ONLY",
            "RF",
            "*NODE FILE",
            "U",
            "*END STEP",
        ]
    return "\n".join(a) + "\n"


import re, json, csv


def parse(f):
    pattern = (
        r"total force .*? set (HEAD|BASE) and time\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)"
    )
    D = {}
    for face, t, *val in re.findall(pattern, (f / "main.dat").read_text()):
        D.setdefault(float(t), {})[face] = np.array(val, float)
    if not set(range(1, 6)) <= set(D):
        raise ValueError("incomplete steps")
    rows = []
    for t, q in sorted(D.items()):
        x = 0.02 * max(0, 1 - abs(t - 4))
        w = 9810 * 600 * (5.95e-10 + 7.85e-9) * np.clip(t - 2, 0, 1)
        res = q["HEAD"] + q["BASE"] - [0, 0, w]
        rows.append([t, x, *q["HEAD"], *q["BASE"], np.linalg.norm(res)])
    data = np.array(rows)
    if not np.isfinite(data).all() or data[:, -1].max() > 0.02:
        raise ValueError("force balance")
    return data


def study():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for nl, n, mu in [
        (False, 2, 0.3),
        (True, 2, 0.3),
        (False, 3, 0.3),
        (False, 2, 0.15),
    ]:
        for m in ["MORTAR", "SURFACE TO SURFACE"]:
            key = f"{m[:3]}_{int(nl)}_{n}_{mu}" + "_r"
            f = CACHE / key
            f.mkdir(parents=True, exist_ok=True)
            (f / "main.inp").write_text(deck(m, nl, n, mu=mu))
            run(f)
            a = parse(f)
            np.savetxt(
                OUT / (key + ".csv"),
                a,
                delimiter=",",
                header="t,x,hx,hy,hz,bx,by,bz,res",
                comments="",
            )
            k = a[a[:, 0] == 4][0]
            info = json.loads((f / "done.json").read_text())
            rows.append(
                [
                    key,
                    k[2],
                    k[7],
                    a[-1, 2],
                    a[:, -1].max(),
                    np.sum((a[1:, 2] + a[:-1, 2]) * np.diff(a[:, 1])) / 2,
                    info["seconds"],
                    info["peakRSS"],
                ]
            )
            print(rows[-1], flush=True)
            with (OUT / "summary.csv").open("w", newline="") as fp:
                w = csv.writer(fp)
                w.writerow(
                    [
                        "id",
                        "shear_N",
                        "normal_base_N",
                        "return_shear_N",
                        "res_N",
                        "work_Nmm",
                        "s",
                        "RSS_B",
                    ]
                )
                w.writerows(rows)

    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for key, *_ in rows:
        if "_0_2_" not in key:
            continue
        q = np.loadtxt(OUT / (key + ".csv"), delimiter=",", skiprows=1)
        q = q[q[:, 0] >= 3]
        kw = dict(
            label=("Mortar" if key.startswith("M") else "Penalty")
            + "  μ="
            + key.split("_")[3],
            linestyle="-" if key.startswith("M") else "--",
            marker=".",
            lw=1.7,
        )
        axes[0].plot(q[:, 1] * 1000, q[:, 2], **kw)
        axes[1].plot(q[:, 0], q[:, 7], **kw)
    for ax in axes:
        ax.grid(alpha=0.2)
    axes[0].set(xlabel="Tangential displacement [μm]", ylabel="Shear [N]")
    axes[1].set(xlabel="Step time", ylabel="Base reaction [N]")
    axes[0].legend(fontsize=8)
    fig.savefig(OUT / "loop.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    study()
