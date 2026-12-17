"""Independent XZ frame model for symmetric-depth load cases. N, mm."""

import numpy as np, pandas as pd
from .mesh import cfg
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.linalg import block_diag
from pathlib import Path


def frame(par, case="LC02", rigid=False, density=12):
    panel = par.get("panel", 24)
    oak = par.get("oak", 40)
    m = cfg("materials")
    s = cfg("study")["screw"]
    t, b, L, n, ks, ew, gap = [par[k] for k in "t b L n ks ew gap".split()]
    pts = []
    blocks = []
    contacts = []
    screws = []
    beams = []
    forces = []

    def node(x):
        pts.append(np.array(x, float))
        return len(pts) - 1

    def dof(i):
        return np.arange(i * 3, 3 * i + 3)

    def off(i, x):
        dx, dz = x - pts[i]
        return np.array([[1, 0, -dz], [0, 1, dx]])

    def link(i, j, x, u, k, contact=False):
        B = u @ np.hstack([off(i, x), -off(j, x)])
        idx = np.r_[dof(i), dof(j)]
        if contact:
            contacts.append((idx, B, k))
        else:
            blocks.append((idx, k * np.outer(B, B)))
        return idx, B

    def beam(i, j, key, w, h):
        d = pts[j] - pts[i]
        l = np.linalg.norm(d)
        c, z = d / l
        R = np.array([[c, z, 0], [-z, c, 0], [0, 0, 1]])
        T = block_diag(R, R)
        E = m[key]["E"] * (1 if key == "Steel" else ew)
        A = w * h
        I = w * h**3 / 12
        K = np.zeros((6, 6))
        K[np.ix_([0, 3], [0, 3])] = E * A / l * np.array([[1, -1], [-1, 1]])
        K[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = (
            E
            * I
            / l**3
            * np.array(
                [
                    [12, 6 * l, -12, 6 * l],
                    [6 * l, 4 * l * l, -6 * l, 2 * l * l],
                    [-12, -6 * l, 12, -6 * l],
                    [6 * l, 2 * l * l, -6 * l, 4 * l * l],
                ]
            )
        )
        index = np.r_[dof(i), dof(j)]
        blocks.append((index, T.T @ K @ T))
        weight = m[key]["rho"] * A * l * 9810
        for k in [i, j]:
            forces.append((3 * k + 1, -weight / 2))
        if key == "Steel":
            beams.append((index, K @ T))

    def line(a, b, key, w, h, stations):
        nodes = [node(a + (b - a) * q) for q in stations]
        for i, j in zip(nodes, nodes[1:]):
            beam(i, j, key, w, h)
        return nodes

    angle = np.deg2rad(10)
    cs = np.cos(angle)
    sn = np.sin(angle)
    U = 326.246826
    D = 214.102866
    foot = 163.677272
    rows = n // 4 if n % 4 == 0 else n // 2
    cols = n // 2 // rows
    pitch = np.linspace(0.2 * L, 0.8 * L, rows)
    a = np.unique(np.round(np.r_[np.linspace(0, L, density + 1), pitch], 5))
    plates = {}
    sides = {}
    supports = []
    for upper, X, Z in [(True, U, 810 + oak / 2), (False, D, 174 - panel / 2)]:
        cuts = np.unique(
            np.round(np.r_[np.linspace(-X, X, 31), -X + a, X - a, -foot, foot], 5)
        )
        nd = line(
            np.array([-X, Z]),
            np.array([X, Z]),
            "Oak" if upper else "Rubber",
            450,
            oak if upper else panel,
            (cuts + X) / (2 * X),
        )

        def nearest(x):
            return nd[np.argmin(abs(cuts - x))]

        if upper:
            center = nearest(0)
            if case == "LC04":
                forces.append((center * 3 + 1, -1000))
            elif case == "LC02":
                for i, j in zip(nd, nd[1:]):
                    for k in (i, j):
                        forces.append(
                            (k * 3 + 1, -400 * (pts[j][0] - pts[i][0]) / (4 * X))
                        )
        else:
            for sign in (-1, 1):
                i = nearest(sign * foot)
                j = node([sign * foot, 0])
                beam(i, j, "Rubber", 88, 44)
                supports.append(j)
        for sign in (-1, 1):
            plates[upper, sign] = [nearest(sign * (X - q)) for q in a]
    length = 636 / cs
    for sign in (-1, 1):
        axis = np.array([sign * sn, cs])
        out = np.array([sign * cs, -sn])
        base = np.array([sign * D, 174]) + panel / 2 * out
        cuts = np.unique(np.round(np.r_[a, length - a, np.linspace(0, length, 15)], 5))
        nd = line(base, base + axis * length, "Rubber", 450, panel, cuts / length)
        for upper in (False, True):
            sides[upper, sign] = [
                nd[np.argmin(abs(cuts - (length - q if upper else q)))] for q in a
            ]
            origin = np.array([sign * (U if upper else D), 810 if upper else 174])
            P = plates[upper, sign]
            S = sides[upper, sign]
            # Unilateral end bearing at the wood shoulder, two strips
            for q in (5, panel - 5):
                loc = origin + [sign * q, 0]
                link(
                    S[0],
                    P[0],
                    loc,
                    np.array([0, -1 if upper else 1]),
                    450 * (panel / 2) * s["compression_N_mm3"] * ew,
                    True,
                )
            first = node(origin)
            for leg, wood, along, normal in [
                ("flat", P, np.array([-sign, 0]), np.array([0, -1 if upper else 1])),
                ("side", S, axis * (-1 if upper else 1), -out),
            ]:
                last = first
                for j, q in enumerate(a):
                    pos = origin + q * along
                    k = node(pos) if j else first
                    if j:
                        beam(last, k, "Steel", 2 * b, t)
                    last = k
                    tributary = (a[min(len(a) - 1, j + 1)] - a[max(0, j - 1)]) / 2
                    link(
                        k,
                        wood[j],
                        pos,
                        normal,
                        2 * b * tributary * s["compression_N_mm3"] * ew,
                        True,
                    )
                    if np.min(abs(pitch - q)) < 0.0001:
                        ka = 1e6 if rigid else s["axial"] * ks
                        kt = 1e6 if rigid else s["shear"] * ks
                        idx, B = link(k, wood[j], pos, normal, ka * cols * 2)
                        _, C = link(k, wood[j], pos, along, kt * cols * 2)
                        screws.append(
                            (upper, sign, leg, q, pos, normal, idx, B, C, ka, kt)
                        )
    dim = len(pts) * 3
    free = np.ones(dim, bool)
    free[[3 * supports[0], 3 * supports[0] + 1, 3 * supports[1] + 1]] = False
    f = np.zeros(dim)
    for i, F in forces:
        f[i] += F

    def assemble(items):
        row, col, val = zip(
            *[
                (np.repeat(ix, len(ix)), np.tile(ix, len(ix)), k.ravel())
                for ix, k in items
            ]
        )
        return coo_matrix(
            (np.concatenate(val), (np.concatenate(row), np.concatenate(col))),
            shape=(dim, dim),
        ).tocsc()

    K = assemble(blocks)
    C = coo_matrix(
        (
            np.concatenate([B for ix, B, k in contacts]),
            (
                np.repeat(np.arange(len(contacts)), 6),
                np.concatenate([ix for ix, B, k in contacts]),
            ),
        ),
        shape=(len(contacts), dim),
    ).tocsr()
    kc = np.array([k for ix, B, k in contacts])
    u = np.zeros(dim)
    for iteration in range(60):
        delta = C @ u + gap
        active = delta < 0
        residual = K @ u + C.T @ (kc * np.minimum(delta, 0)) - f
        if abs(residual[free]).max() < 0.002:
            break
        A = K + C.T @ C.multiply((active * kc)[:, None])
        du = np.zeros(dim)
        du[free] = spsolve(A[free][:, free], -residual[free])

        def energy(x):
            return (
                0.5 * x @ (K @ x) - f @ x + 0.5 * kc @ np.minimum(C @ x + gap, 0) ** 2
            )

        step = 1.0
        while (
            step > 1e-5
            and energy(u + step * du) > energy(u) + 1e-4 * step * residual @ du
        ):
            step *= 0.5
        u += step * du
    else:
        raise ValueError(
            "contact residual " + str((par, case, abs(residual[free]).max()))
        )
    loads = []
    for upper, sign, leg, q, pos, normal, idx, B, Cs, ka, kt in screws:
        for y0 in (-360, -90):
            for y in np.linspace(-b / 4, b / 4, cols) if cols > 1 else [0]:
                loads.append(
                    dict(
                        upper=upper,
                        side=sign,
                        leg=leg,
                        q=q,
                        x=pos[0],
                        y=y0 + y,
                        z=pos[1],
                        nx=normal[0],
                        nz=normal[1],
                        pull=max(0.0, ka * (B @ u[idx])),
                        shear=abs(kt * (Cs @ u[idx])),
                        opening=B @ u[idx],
                    )
                )
    rot = max(
        abs(u[3 * P[0] + 2] - u[3 * sides[key][0] + 2]) for key, P in plates.items()
    )
    M = np.array([B @ u[ix] for ix, B in beams]).reshape(-1, 3) / 2
    normal = abs(M[:, 0]) / (b * t) + 6 * abs(M[:, 2]) / (b * t * t)
    stress = max(normal.max(), np.sqrt(3) * 1.5 * abs(M[:, 1]).max() / (b * t))
    shear = max(r["shear"] for r in loads)
    return dict(
        **par,
        steel_kg=16 * L * b * t * 7.85e-6,
        uz=-u[3 * center + 1],
        deg=np.rad2deg(rot),
        stress=stress,
        sf=m["Steel"]["yield"] / stress,
        pull=max(r["pull"] for r in loads),
        shear=shear,
        bearing=shear / (s["diameter"] * s["embed"]),
        opening=max(r["opening"] for r in loads),
        indent=max(0, -min(delta)),
        iterations=iteration,
        residual=abs(residual[free]).max(),
    ), loads


def study():
    config = cfg("study")
    base = config["base"]
    rows = []
    screws = []
    options = [
        ("base", base),
        ("stiff", base),
        ("CAD_ideal", dict(base, t=3, b=30, L=35, n=6)),
        ("trial", dict(base, t=4.5, b=80, L=100, n=8)),
    ]
    for k, vals in config["values"].items():
        options.extend((k, dict(base, **{k: v})) for v in vals if v != base[k])
    for case in ["LC02", "LC04"]:
        for k, par in options:
            vals, loads = frame(par, case, k == "stiff")
            rows.append(dict(case=case, var=k, **vals))
            screws.extend(dict(index=len(rows), case=case, var=k, **r) for r in loads)
    out = Path("results")
    out.mkdir(exist_ok=True)
    pd.DataFrame(screws).to_csv(out / "screws.csv", index=False)
    df = pd.DataFrame(rows)
    df.to_csv(out / "study.csv", index=False)
    print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    study()
