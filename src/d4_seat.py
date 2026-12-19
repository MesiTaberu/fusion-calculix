"""Elastic screw head and countersink. Local +z into wood, shear along +x.
Half solid, radial sector bricks, collapsed axis, 2x2x2 Gauss.
"""

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import splu
from itertools import product
import pandas as pd
from pathlib import Path
import yaml

cfg = yaml.safe_load(Path("config/d4_seat.yaml").read_text())
out = Path("results/D4_seat")
out.mkdir(exist_ok=True, parents=True)


def mesh(n, R):
    pts = {}
    cells = []
    h = 5 * n

    def node(part, j, i, k):
        z = np.interp(k, [0, n, n + 1, 3 * n + 1], [0, 2.25, 2.5, 6])
        if part == 0:
            r = max(5 - z, 2.75) + (R - max(5 - z, 2.75)) * i / (2 * n)
        else:
            r = max(5 - z, 2.5) * i / (2 * n)
        a = j * np.pi / h
        key = (part, round(r * np.cos(a), 10), round(r * np.sin(a), 10), z)
        return pts.setdefault(key, len(pts))

    for part in [0, 1]:
        ids = np.array(
            [
                [
                    [node(part, j, i, k) for k in range(3 * n + 2)]
                    for i in range(2 * n + 1)
                ]
                for j in range(h + 1)
            ]
        )
        for j, i, k in product(range(h), range(2 * n), range(3 * n + 1)):
            cells.append(
                [ids[j + b, i + a, k + c] for a, b, c in product(range(2), repeat=3)]
            )
    contact = []
    for j, k in product(range(h + 1), range(n + 1)):
        a = np.pi * j / h
        # nodal integral of r times linear basis through slope
        r = 5 - k * 2.25 / n
        w = np.sqrt(2) * 2.25 / n * np.pi / h * (0.5 if j in (0, h) else 1)
        w *= (r - 0.75 / n) / 2 if k == 0 else (r + 0.75 / n) / 2 if k == n else r
        contact.append(
            [node(0, j, 0, k), node(1, j, 2 * n, k), np.cos(a), np.sin(a), 1, w]
        )
    part, *xyz = np.array(list(pts)).T
    return np.array(xyz).T, part, np.array(cells), np.array(contact)


def strains(x, e):
    v = x[e]
    signs = np.array(list(product([-1, 1], repeat=3)))
    for q in signs / np.sqrt(3):
        d = np.stack(
            [
                signs[:, a] * np.prod(np.delete(1 + signs * q, a, axis=1), axis=1) / 8
                for a in range(3)
            ],
            axis=1,
        )
        J = d.T @ v
        w = np.linalg.det(J)
        assert min(w) > 0
        g = np.linalg.solve(J, np.broadcast_to(d.T, J.shape[:1] + d.T.shape))
        B = np.zeros((len(e), 6, 24))
        for i in range(3):
            B[:, i, i::3] = g[:, i]
        for k, (i, j) in enumerate([(0, 1), (1, 2), (2, 0)], 3):
            B[:, k, i::3] = g[:, j]
            B[:, k, j::3] = g[:, i]
        yield B, w


def model(n, R):
    x, p, e, c = mesh(n, R)
    nu = cfg["nu"]
    D = np.diag([2.0, 2, 2, 1, 1, 1])
    D[:3, :3] += 2 * nu / (1 - 2 * nu)
    D *= cfg["E"] / (2 * (1 + nu))
    dof = np.arange(x.size).reshape(x.shape)
    clamp = (p == 0) & np.isclose(np.linalg.norm(x[:, :2], axis=1), R)
    end = (p == 1) & (x[:, 2] == 6)
    fix = np.repeat(clamp[:, None], 3, axis=1)
    fix[np.isclose(x[:, 1], 0) | end, 1] = True
    dof[end] = dof[end][0]
    dof[fix] = -1
    labels, idx = np.unique(dof.ravel(), return_inverse=True)
    dof = idx.reshape(x.shape)
    loc = dof[e].reshape(len(e), 24)
    ke = np.zeros((len(e), 24, 24))
    for b, w in strains(x, e):
        ke += ((b.swapaxes(1, 2) @ D) @ b) * w[:, None, None]
    K = coo_matrix(
        (ke.ravel(), (loc.repeat(24, axis=1).ravel(), np.tile(loc, 24).ravel())),
        shape=(len(labels),) * 2,
    ).tocsr()
    del ke
    norm = c[:, 2:5] / np.sqrt(2)
    area = c[:, -1]
    C = coo_matrix(
        (
            np.c_[norm, -norm].ravel(),
            (np.arange(len(c)).repeat(6), dof[c[:, :2].astype(int)].ravel()),
        ),
        shape=(len(c), len(labels)),
    ).tocsr()
    assert np.isclose(area.sum() * 2, np.pi * (25 - 2.75**2) * np.sqrt(2))
    P0 = cfg["penalty"]
    A = K + C.T @ C.multiply((P0 * area)[:, None])
    lu = splu(A[1:, 1:].tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0)
    H = np.empty((len(area), len(area)))
    for i in range(0, len(area), 12):
        H[:, i : i + 12] = C[:, 1:] @ lu.solve(C[i : i + 12, 1:].T.toarray())

    def solve(ax, sh, P):
        F = np.zeros(len(labels))
        F[dof[end][0, [0, 2]]] = [sh / 2, ax / 2]
        free = lu.solve(F[1:])
        g0 = C[:, 1:] @ free
        active = np.ones(len(area), bool)
        for it in range(30):
            delta = area * (P0 - P * active)
            gap = np.linalg.solve(np.eye(len(area)) - H * delta, g0)
            if np.array_equal(active, gap < 0):
                break
            active = gap < 0
        else:
            raise ValueError("contact convergence")
        U = np.r_[0, free + lu.solve(C[:, 1:].T @ (delta * gap))]
        assert np.max(abs(C @ U - gap)) < 1.0e-9
        pressure = np.maximum(-gap, 0) * P
        force = pressure * area
        residual = np.max(abs(2 * (force @ norm)[[0, 2]] - [sh, ax]))
        assert residual < 1.0e-5
        plate = p[e[:, 0]] == 0
        u = U[loc]
        vm = []
        rf = np.zeros_like(x)
        for b, w in strains(x, e):
            sig = (D @ (b @ u[:, :, None]))[:, :, 0]
            np.add.at(
                rf,
                e,
                ((b.swapaxes(1, 2) @ sig[:, :, None])[:, :, 0] * w[:, None]).reshape(
                    -1, 8, 3
                ),
            )
            s = sig[plate]
            vm.append(
                np.sqrt(
                    1.5 * ((s[:, :3] - s[:, :3].mean(1, keepdims=True)) ** 2).sum(1)
                    + 3 * (s[:, 3:] ** 2).sum(1)
                )
            )
        moment = 2 * np.cross(x[clamp | end], rf[clamp | end])[:, 1].sum()
        assert (
            abs(moment) < 1.0e-4
            and np.max(abs(2 * rf[clamp].sum(0)[[0, 2]] + [sh, ax])) < 1.0e-5
        )
        assert max(np.linalg.norm(U[dof], axis=1)) < 0.1
        data = pd.DataFrame(
            dict(
                angle=np.degrees(np.arccos(c[:, 2])),
                depth=x[c[:, 0].astype(int), 2],
                pressure=pressure,
                gap=gap,
                half_area=area,
            )
        )
        return (
            dict(
                n=n,
                dof=len(labels) - 1,
                R=R,
                P=P,
                iterations=it + 1,
                pressure=pressure.max(),
                mean=force.sum() / area[active].sum(),
                contact_pct=100 * area[active].sum() / area.sum(),
                opening_um=1000 * gap.max().clip(0),
                penetration_um=-1000 * gap.min(),
                plate_vm=np.max(vm),
                force_err=residual,
                moment_err=moment,
                shaft_moment=2 * np.cross(x[end] - [0, 0, 6], rf[end])[:, 1].sum(),
            ),
            data,
        )

    return solve


def study():
    df = pd.read_csv("results/D4_VV/screws.csv")
    df = df[df.mesh == np.where(df.case == "LC11", "C", "B")]
    rows = []
    for n, R in [(i, cfg["radius"]) for i in cfg["levels"]] + [(4, 7.5), (4, 9.5)]:
        calc = model(n, R)
        for case, g in df.groupby("case"):
            a = g.loc[g.axial.idxmax()]
            for pre in cfg["preloads"]:
                if R != cfg["radius"] and (case != "LC05" or pre):
                    continue
                for factor in (
                    [0.25, 1, 4]
                    if n == 4 and R == cfg["radius"] and case == "LC05" and not pre
                    else [1]
                ):
                    row, mapdata = calc(a.axial + pre, a.shear, cfg["penalty"] * factor)
                    row.update(
                        case=case,
                        label=a.label,
                        hole=a.row,
                        pre=pre,
                        axial=a.axial,
                        shear=a.shear,
                    )
                    rows.append(row)
                    print(
                        n,
                        R,
                        case,
                        pre,
                        factor,
                        row["pressure"],
                        row["contact_pct"],
                        flush=True,
                    )
                    if n == max(cfg["levels"]):
                        mapdata.to_csv(out / f"{case}_{pre}.csv", index=False)
                    pd.DataFrame(rows).to_csv(out / "study.csv", index=False)
        del calc


if __name__ == "__main__":
    study()
