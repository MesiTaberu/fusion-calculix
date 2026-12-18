"""Read ccx fields, audit equilibrium in the original CAD coordinate system."""

import json, numpy as np, pandas as pd
from .post import dat, frd, vm
from .jobs import variant, sha, ROOT
from .wood import library


def rotation(x, e, p, names, u):
    angles = []

    def fit(j, near):
        ids = np.unique(e[p == j])
        ids = ids[near[ids]]
        q = x[ids] - x[ids].mean(0)
        du = u[ids] - u[ids].mean(0)
        M = np.eye(3) * (q * q).sum() - q.T @ q
        return np.linalg.solve(M, np.cross(q, du).sum(0))[1]

    for j, name in enumerate(names):
        if not name.startswith(("Upper", "Lower")):
            continue
        c = x[np.unique(e[p == j])].mean(0)
        near = np.linalg.norm(x - c, axis=1) < 60
        angles.append(
            abs(
                np.degrees(
                    fit(2 if c[0] < 0 else 3, near)
                    - fit(0 if name.startswith("Upper") else 1, near)
                )
            )
        )
    return max(angles)


def extract(base, level, variant_name, folder):
    joint = folder.parent.name == "joint"
    f = folder.parents[1] / "fixed" if joint else folder
    meta = json.loads((f / "loads.json").read_text())
    cases = [folder.name] if joint else list(meta)
    mesh = folder / "split.npz" if joint else f.parent / "mesh.npz"
    report = folder / "metrics.json"
    stamp = sha(ROOT / "src/metrics.py") + sha(folder / "complete.json")
    if report.exists():
        prev = json.loads(report.read_text())
        if stamp == prev["stamp"] and all(
            (folder / (c + ".npz")).exists() for c in cases
        ):
            return prev["rows"]
    d = np.load(mesh)
    x, e, p, names = [d[k] for k in ["x", "e", "p", "names"]]
    mat = library()
    props = [
        (
            "Oak"
            if n == "Oak"
            else "Steel" if n.startswith(("Upper", "Lower")) else "Rubber"
        )
        for n in names
    ]
    steel = np.array(props)[p] == "Steel"
    density = np.array([mat[k]["rho"]["value"] for k in props])
    v = x[e[:, :4]]
    J = np.linalg.det(v[:, 1:] - v[:, :1])
    vol = J / 6
    if J.min() <= 0:
        raise ValueError("inverted cell")
    mass = vol * density[p]
    cg = mass @ v.mean(1) / mass.sum()
    manifest = json.loads((variant(variant_name) / "cad/parts.json").read_text())
    cad = np.array([manifest[n]["volume"] for n in names])
    solid_vol = np.bincount(p, weights=vol)
    sig = json.loads((base / "input.json").read_text())
    g = sig["settings"]["loads"]["gravity"]
    weight = mass * g
    W = weight.sum()
    gravity = -np.bincount(
        e.ravel(), weights=(weight[:, None] * np.array([-0.05] * 4 + [0.2] * 6)).ravel()
    )
    bottom = np.flatnonzero(abs(x[:, 2] - 150) < 1e-5)
    top = np.flatnonzero(abs(x[:, 2] - x[:, 2].max()) < 1e-5)
    mid = top[np.linalg.norm(x[top, :2] - [0, -225], axis=1).argmin()]
    info = json.loads((folder / "complete.json").read_text())
    stats = dict(
        nodes=len(x),
        elements=len(e),
        dof=3 * len(x),
        floor_nodes=len(bottom),
        mass_kg=1000 * mass.sum(),
        mass_error_pct=100 * (mass.sum() / (cad @ density) - 1),
        max_vol_error_pct=100 * max(abs(solid_vol / cad - 1)),
        cg_x=cg[0],
        cg_y=cg[1],
        cg_z=cg[2],
        min_jacobian=J.min(),
        min_sicn=np.load(f.parent / "mesh.npz")["quality"].min(),
        seconds=info["elapsed"],
        peak_mib=info["peakRSS"] / 2**20,
        solver=sig["solver"]["version"],
    )
    if joint:
        stats.update(json.loads((folder / "summary.json").read_text()))
        a = pd.read_csv(folder / "active.csv")
        stats.update(iterations=len(a), contact_error=a.violation.iloc[-1])
    dset = dat(folder / "main.dat")
    rows = []
    if len(np.loadtxt(folder / "main.sta", skiprows=2, ndmin=2)) != len(cases):
        raise ValueError("incomplete steps")
    for c, r in zip(cases, frd(folder / "main.frd", len(x)), strict=True):
        U, R, S, H = [next(dset) for _ in range(4)]
        if (
            not np.array_equal(U[:, 0], np.arange(1, len(x) + 1))
            or not np.array_equal(R[:, 0], U[:, 0])
            or not np.array_equal(S[:, 0], np.repeat(np.arange(1, len(e) + 1), 4))
        ):
            raise ValueError("DAT numbering")
        u = U[:, 1:]
        ip = S[:, 2:].reshape(-1, 4, 6)
        en = vol * H[:, 2].reshape(-1, 4).mean(1)
        rf = R[:, 1:].copy()
        rf[:, 2] -= gravity
        np.savez(
            folder / (c + ".npz"),
            u=u,
            S=r["STRESS"],
            E=r["TOSTRAIN"],
            ip=ip,
            energy=en,
            rf_floor=rf[bottom],
        )
        applied = meta[c]
        F = np.array(applied["F"])
        pt = np.array(applied["xyz"])
        M = np.cross(pt, F)
        res = rf[bottom].sum(0) + F - [0, 0, W]
        torque = np.cross(x[bottom], rf[bottom]).sum(0) + M + np.cross(cg, [0, 0, -W])
        load = sig["settings"]["loads"]["cases"][c]
        reqF = np.zeros(3)
        reqM = np.zeros(3)
        for a in load.get("parts", [load]):
            reqF += a["F"]
            reqM += np.cross([*a.get("xy", [0, -225]), x[:, 2].max()], a["F"])
        intended = load.get(
            "xy", [0, -225] if c != "LC11" else [0, (-225 * 4 - 400 * 5) / 9]
        )
        stress = vm(ip[steel]).max()
        rows.append(
            dict(
                stats,
                case=c,
                max_norm=np.linalg.norm(u, axis=1).max(),
                top_norm=np.linalg.norm(u[top], axis=1).max(),
                uz_abs=abs(u[top, 2]).max(),
                vertical_mm=abs(u[:, 2]).max(),
                horizontal_mm=np.linalg.norm(u[:, :2], axis=1).max(),
                center_z=u[mid, 2],
                center_x=u[mid, 0],
                center_y=u[mid, 1],
                rotation_deg=rotation(x, e, p, names, u),
                steel_ip_vm=stress,
                steel_sf=mat["Steel"]["yield"]["value"] / stress,
                force_error=max(abs(res)),
                moment_error=max(abs(torque)),
                floor_error=abs(u[bottom]).max(),
                frd_error=abs(u - r["DISP"]).max(),
                area_mm2=applied["area"],
                load_x=pt[0],
                load_y=pt[1],
                center_error=np.linalg.norm(pt[:2] - intended),
                load_force_error=max(abs(F - reqF)),
                load_moment_error=max(abs(reqM - M)),
                mx=M[0],
                my=M[1],
                mz=M[2],
                fx=F[0],
                fy=F[1],
                fz=F[2],
            )
        )
    report.write_text(json.dumps(dict(rows=rows, stamp=stamp), allow_nan=False))
    return rows
