from .mesh import cfg
from .post import dat
import numpy as np, json, pandas as pd
from pathlib import Path


def inventory():
    m = cfg("materials")
    geo = cfg("geometry")
    parts = json.loads(Path(geo["manifest"]).read_text())
    rows = []
    for name, a in parts.items():
        mat = next(v for k, v in geo["parts"].items() if name.startswith(k))
        rows.append(
            [
                name,
                mat,
                *a["min"],
                *a["max"],
                *(np.array(a["max"]) - a["min"]),
                *a["cog"],
                a["volume"],
                a["volume"] * m[mat]["rho"] * 1000,
            ]
        )
    df = pd.DataFrame(
        rows,
        columns="name material xmin ymin zmin xmax ymax zmax dx dy dz cx cy cz mm3 kg".split(),
    )
    df.to_csv("docs/inventory.csv", index=False)
    print(
        "mass kg",
        df.kg.sum(),
        "cg",
        np.average(df[["cx", "cy", "cz"]], weights=df.kg, axis=0),
    )
    print(df.groupby("material")[["mm3", "kg"]].sum())
    return df


def inspect_joint(path):
    d = np.load(path / "split.npz")
    x, e, p = d["x"], d["e"], d["p"]
    data = dat(path / "main.dat")
    u = next(data)[:, 1:]
    rf = next(data)[:, 1:]
    v = x[e[:, :4]]
    vol = np.linalg.det(v[:, 1:] - v[:, :1]) / 6
    m = cfg("materials")
    rho = np.array([m[k]["rho"] for k in ["Oak"] + ["Rubber"] * 7 + ["Steel"] * 8])
    w = vol * rho[p] * 9810
    rf[:, 2] += np.bincount(
        e.ravel(), weights=(w[:, None] * np.array([-0.05] * 4 + [0.2] * 6)).ravel()
    )
    f = x[:, 2] < 1e-5
    load = json.loads((path.parents[1] / "minimal/loads.json").read_text())[path.name]
    force = rf[f].sum(0) + load["F"] - [0, 0, w.sum()]
    moment = (
        np.cross(x[f], rf[f]).sum(0)
        + np.cross(load["xyz"], load["F"])
        + np.cross(w @ v.mean(1), [0, 0, -1])
    )

    def fit(j, mask):
        ids = np.unique(e[p == j])
        ids = ids[mask[ids]]
        q = x[ids] - x[ids].mean(0)
        A = np.vstack([np.c_[np.eye(3), np.cross(np.eye(3), r).T] for r in q])
        sol = np.linalg.lstsq(A, u[ids].ravel(), rcond=None)[0]
        return sol[4], np.linalg.norm(
            (A @ sol - u[ids].ravel()).reshape(-1, 3), axis=1
        ).max()

    rows = []
    for j in range(8, 16):
        n = np.unique(e[p == j])
        c = x[n].mean(0)
        mask = np.linalg.norm(x - c, axis=1) < 60
        r1, _ = fit(2 if c[0] < 0 else 3, mask)
        r2, _ = fit(0 if c[2] > 500 else 1, mask)
        _, warp = fit(j, mask)
        rows.append([j, np.rad2deg(r1 - r2), warp])
    df = pd.DataFrame(rows, columns=["part0", "deg", "steel_nonrigid_mm"])
    df.to_csv(path / "rotation.csv", index=False)
    print(
        path,
        "rotation",
        abs(df.deg).max(),
        "warp",
        df.steel_nonrigid_mm.max(),
        "residual",
        max(abs(force)),
        max(abs(moment)),
    )
    assert abs(force).max() < 0.01 and abs(moment).max() < 1


def main():
    df = inventory()
    stats = []
    frames = []
    joints = []
    for level in ["coarse", "medium", "fine"]:
        folder = Path("results") / level
        d = np.load(folder / "mesh.npz")
        x = d["x"]
        floor = x[x[:, 2] < 0.0001]
        A = np.vstack(
            [np.c_[np.eye(3), np.cross(np.eye(3), q).T][2] for q in floor]
            + [
                np.c_[np.eye(3), np.cross(np.eye(3), q).T][axis]
                for q, axis in [(floor[0], 0), (floor[0], 1), (floor[1], 1)]
            ]
        )
        # use actual pins
        pins = (folder / "minimal/boundary.inp").read_text().splitlines()[2:]
        for row, line in enumerate(pins):
            i = int(line.split(",")[0]) - 1
            if row:
                A[-1] = np.c_[np.eye(3), np.cross(np.eye(3), x[i]).T][1]
            else:
                A[-3:-1] = np.c_[np.eye(3), np.cross(np.eye(3), x[i]).T][:2]
        assert np.linalg.matrix_rank(A) == 6
        bal = pd.read_csv(folder / "minimal/balance.csv")
        assert (
            bal[["Rx", "Ry", "Rz"]].abs().max().max() < 0.01
            and bal[["Mx", "My", "Mz"]].abs().max().max() < 0.1
        )
        stats.append(
            [
                level,
                len(x),
                len(d["e"]),
                d["quality"].min(),
                bal.W.iloc[0] / 9.81,
                bal.frd_error.max(),
            ]
        )
        frame = pd.read_csv(folder / "minimal/summary.csv")
        frame["level"] = level
        frames.append(frame)
        for path in list(folder.glob("joint/LC*")) + list(folder.glob("stiff/LC*")):
            if (path / "summary.json").exists():
                inspect_joint(path)
                joints.append(
                    dict(
                        level=level,
                        model=path.parent.name,
                        case=path.name,
                        **json.loads((path / "summary.json").read_text()),
                    )
                )
    print(stats)
    pd.DataFrame(
        stats, columns="level nodes elements minSICN mass_kg frd_mm".split()
    ).to_csv("docs/quality.csv", index=False)
    pd.DataFrame(joints).to_csv("docs/joints.csv", index=False)
    a = pd.concat(frames)
    for k in ["uz_abs", "steel_ip_vm", "max_norm", "spread"]:
        a[k + "_pct"] = a.groupby("case")[k].pct_change() * 100
    a.to_csv("docs/convergence.csv", index=False)
    mu = cfg("boundary")["mu"]
    W = df.kg.sum() * 9.81
    for half in (185.677, 200.677, 225):
        print(
            "support",
            half,
            "LC05",
            half - 260000 / (1000 + W),
            "lateral",
            W * half / 850,
            "slide",
            W * mu,
        )
    L = 2 * 338.43
    Z = 450 * 40**2 / 6
    I = Z * 20
    for load, dist in [(400, True), (1000, False)]:
        M = load * L / (8 if dist else 4)
        bend = load * L**3 / (12150 * I) * (5 / 384 if dist else 1 / 48)
        print("beam", load, M / Z, bend, "fixed-end", load * L / (12 if dist else 8))


if __name__ == "__main__":
    main()
