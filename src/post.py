from .mesh import cfg
import numpy as np, pandas as pd, json, sys
from pathlib import Path


def frd(path, n):
    with path.open() as f:
        record = {}
        for line in f:
            if not line.startswith(" -4"):
                continue
            k = line.split()[1]
            if k not in ["DISP", "STRESS", "TOSTRAIN"]:
                continue
            a = np.zeros((n, 3 if k == "DISP" else 6))
            count = 0
            for l in f:
                if l.startswith(" -3"):
                    break
                if l.startswith(" -1"):
                    a[int(l[3:13]) - 1] = [
                        float(l[j : j + 12])
                        for j in range(13, 13 + 12 * a.shape[1], 12)
                    ]
                    count += 1
            assert count == n
            record[k] = a
            if len(record) == 3:
                yield record
                record = {}


def dat(path):
    with path.open() as f:
        for l in f:
            if not l.startswith(
                (" displacements", " forces", " stresses", " internal energy density")
            ):
                continue
            next(f)
            lines = []
            for l in f:
                if not l.strip():
                    break
                lines.append(l)
            yield np.fromstring("".join(lines), sep=" ").reshape(len(lines), -1)


def vm(s):
    a, b, c, d, e, f = np.moveaxis(s, -1, 0)
    return np.sqrt(
        0.5 * ((a - b) ** 2 + (a - c) ** 2 + (b - c) ** 2) + 3 * (d * d + e * e + f * f)
    )


def sections(x, e, p, names):
    # traction quadrature on horizontal section of each intersected tet
    gp = 0.13819660112501 + np.eye(4) * 0.44721359549996
    from itertools import combinations

    for side in ["SideL", "SideR"]:
        for z in (220, 760):
            X = x[e[:, :4]]
            idx = np.where(
                (names[p] == side) & (X[:, :, 2].min(1) < z) & (X[:, :, 2].max(1) >= z)
            )[0]
            q = []
            weights = []
            ids = []
            shape = []
            for i in idx:
                v = X[i]
                poly = []
                for a, b in combinations(range(4), 2):
                    if (v[a, 2] < z) == (v[b, 2] < z):
                        continue
                    poly.append(
                        v[a] + (v[b] - v[a]) * (z - v[a, 2]) / (v[b, 2] - v[a, 2])
                    )
                poly = np.array(poly)
                mid = poly.mean(0)
                u = poly - mid
                poly = poly[np.argsort(np.arctan2(u[:, 1], u[:, 0]))]
                for a, b in zip(poly, np.roll(poly, 1, 0)):
                    tri = np.array([a, b, mid])
                    area = np.linalg.norm(np.cross(a - mid, b - mid)) * 0.5
                    pts = (np.eye(3) * 0.5 + 1 / 6) @ tri
                    shape.extend(
                        np.c_[pts, np.ones(3)]
                        @ np.linalg.inv(gp @ np.c_[v, np.ones(4)])
                    )
                    q.extend(pts)
                    weights.extend([area / 3] * 3)
                    ids.extend([i] * 3)
            if q:
                yield (
                    side,
                    z,
                    np.array(ids),
                    np.array(shape),
                    np.array(q),
                    np.array(weights),
                )


def post(level, fixed=False):
    folder = Path("results") / level
    fixed = fixed or cfg("boundary")["support"] == "fixed"
    root = folder / ("fixed" if fixed else "minimal")
    D = np.load(folder / "mesh.npz")
    x, e, p, names = [D[k] for k in ("x", "e", "p", "names")]
    geo = cfg("geometry")
    mat = cfg("materials")
    bc = cfg("boundary")
    g = cfg("loads")["gravity"]
    props = [next(v for k, v in geo["parts"].items() if n.startswith(k)) for n in names]
    steel = np.array(props)[p] == "Steel"
    top = np.unique(e[names[p] == cfg("loads")["surface"]])
    top = top[x[top, 2] > x[:, 2].max() - 1e-4]
    feet = {n: np.unique(e[names[p] == n]) for n in names if n.startswith("Foot")}
    from scipy.spatial import ConvexHull

    floor = np.where(x[:, 2] < bc["floor"] + 1e-4)[0]
    hull = ConvexHull(x[floor, :2]).equations
    v = x[e[:, :4]]
    vol = np.linalg.det(v[:, 1:] - v[:, :1]) / 6
    assert vol.min() > 0
    mass = vol * np.array([mat[k]["rho"] for k in props])[p]
    W = g * mass.sum()
    cg = mass @ v.mean(1) / mass.sum()
    gz = -g * np.bincount(
        e.ravel(), weights=(mass[:, None] * np.array([-0.05] * 4 + [0.2] * 6)).ravel()
    )
    loads = json.loads((root / "loads.json").read_text())
    data = dat(root / "main.dat")
    assert len(np.loadtxt(root / "main.sta", skiprows=2, ndmin=2)) == len(loads)
    cvg = [
        s
        for s in (root / "main.cvg").read_text().splitlines()
        if s.strip() and s.split()[0].isdigit()
    ]
    cuts = list(sections(x, e, p, names))
    rows = []
    balance = []
    energy = []
    sect = []
    supports = []
    for (case, c), r in zip(loads.items(), frd(root / "main.frd", len(x)), strict=True):
        U, R, S, H = [next(data) for _ in range(4)]
        assert np.all(U[:, 0] == np.arange(1, len(x) + 1)) and np.array_equal(
            U[:, 0], R[:, 0]
        )
        assert np.all(S[:, 0] == np.repeat(np.arange(len(e)) + 1, 4))
        u = U[:, 1:]
        err = abs(u - r["DISP"]).max()
        assert err < 1e-5 * max(1, abs(u).max())
        ip = S[:, 2:].reshape(-1, 4, 6)
        en = vol * H[:, 2].reshape(-1, 4).mean(1)
        for side, z, ids, sh, q, w in cuts:
            tr = np.einsum("ij,ijk->ik", sh, ip[ids][:, :, [4, 5, 2]]) * w[:, None]
            cen = w @ q / w.sum()
            sect.append(
                [case, side, z, *cen, *tr.sum(0), *np.cross(q - cen, tr).sum(0)]
            )
        rf = R[:, 1:].copy()
        rf[:, 2] -= gz
        totals = []
        for i, n in enumerate(names):
            energy.append([case, n, en[p == i].sum(), en[p == i].sum() / en.sum()])
            if n in feet:
                j = np.intersect1d(feet[n], floor)
                force = rf[j].sum(0)
                totals.append(force[2])
                supports.append([case, n, *force, *u[j].mean(0)])
        F = np.array(c["F"])
        M = np.cross(c["xyz"], F) + np.cross(cg, [0, 0, -W])
        res = rf[floor].sum(0) + F - [0, 0, W]
        moment = np.cross(x[floor], rf[floor]).sum(0) + M
        N = W - F[2]
        M_floor = M - np.cross([0, 0, bc["floor"]], F)
        cop = np.array([M_floor[1], -M_floor[0]]) / N
        margin = -np.max(hull[:, :2] @ cop + hull[:, 2])
        if fixed:
            cop[:] = np.nan
            margin = np.nan
        balance.append(
            [
                case,
                W,
                *res,
                *moment,
                err,
                *cop,
                margin,
                np.nan if fixed else np.linalg.norm(F[:2]) / N,
                None if fixed else bool(np.linalg.norm(F[:2]) > bc["mu"] * N),
                len(cvg),
            ]
        )
        mid = top[
            np.linalg.norm(
                x[top, :2] - (x[:, :2].min(0) + x[:, :2].max(0)) / 2, axis=1
            ).argmin()
        ]
        edge = top[x[top, 1] < x[top, 1].min() + 0.01]
        spread = (
            np.mean(
                [
                    u[np.intersect1d(feet["FootR" + j], floor), 0].mean()
                    - u[np.intersect1d(feet["FootL" + j], floor), 0].mean()
                    for j in ("Front", "Rear")
                ]
            )
            if {"FootRFront", "FootLFront", "FootRRear", "FootLRear"}.issubset(feet)
            else np.nan
        )
        rows.append(
            [
                case,
                abs(u[top, 2]).max(),
                u[mid, 2],
                abs(u[edge, 2]).max(),
                *u[mid, :2],
                np.linalg.norm(u[top], axis=1).max(),
                spread,
                min(totals, default=np.nan),
                vm(ip[steel]).max() if steel.any() else np.nan,
                en.sum(),
            ]
        )
        np.savez(
            root / (case + ".npz"),
            u=u,
            S=r["STRESS"],
            E=r["TOSTRAIN"],
            ip=ip,
            rf_floor=rf[floor],
            energy=en,
        )
    for name, items, cols in [
        (
            "summary",
            rows,
            "case uz_abs center_z edge_abs center_x center_y max_norm spread min_foot_N steel_ip_vm energy",
        ),
        (
            "balance",
            balance,
            "case W Rx Ry Rz Mx My Mz frd_error copX copY tip_margin mu_required sliding cvg_rows",
        ),
        ("energy", energy, "case part Nmm fraction"),
        ("sections", sect, "case side z cx cy cz Fx Fy Fz Mx My Mz"),
        ("feet", supports, "case foot Fx Fy Fz ux uy uz"),
    ]:
        frame = pd.DataFrame(items, columns=cols.split())
        frame.to_csv(root / (name + ".csv"), index=False)
        if name in ["summary", "balance"]:
            print(frame.round(5).to_string(index=False))


if __name__ == "__main__":
    post(sys.argv[1], "fixed" in sys.argv)
