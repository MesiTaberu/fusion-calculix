"""Unit load transfer from M5 shank via an E insert into the timber.
Linear bonded equivalent threads. Coordinates L,R,T, T into timber.
"""

from itertools import product
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from .d4_seat import strains
from .wood import library, ORDER, compliance


def local(mat, R=9, n=16):
    values = library()[mat]

    def iso(E, v):
        return np.linalg.inv(compliance([E] * 3 + [v] * 3 + [E / (2 + 2 * v)] * 3))

    D = np.array(
        [
            iso(205000, 0.30),
            iso(85000, 0.30),
            np.linalg.inv(compliance([values[k]["value"] for k in ORDER])),
        ]
    )
    D = D[:, [0, 1, 2, 3, 5, 4], :][:, :, [0, 1, 2, 3, 5, 4]]
    pts = {}
    e = []
    p = []
    radii = [0, 1.25, 2.5, 3.2, 3.9, 4.5, 5.5, 7, R]
    depths = [0, 1.5, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 19, 21, 24]

    def node(i, j, k, part):
        a = j * 2 * np.pi / n
        r = radii[i]
        key = (
            round(r * np.cos(a), 9),
            round(r * np.sin(a), 9),
            depths[k],
            int(part == 0 and depths[k] < 3),
        )
        return pts.setdefault(key, len(pts))

    for i, j, k in product(range(len(radii) - 1), range(n), range(len(depths) - 1)):
        z = depths[k]
        if i >= 4 or z >= 14:
            part = 2
        elif i < 2 and z < 10:
            part = 0
        elif i >= 2 and z < 13:
            part = 1
        else:
            continue
        p.append(part)
        e.append(
            [node(i + a, j + b, k + c, part) for a, b, c in product(range(2), repeat=3)]
        )
    x = np.array(list(pts))[:, :3]
    p = np.array(p)
    e = np.array(e)
    dof = np.arange(x.size).reshape(x.shape)
    fix = np.isclose(np.linalg.norm(x[:, :2], axis=1), R)
    dof[fix] = -1
    end = np.unique(e[p == 0])
    end = end[x[end, 2] == 0]
    dof[end] = dof[end[0]]
    labels, idx = np.unique(dof.ravel(), return_inverse=True)
    dof = idx.reshape(x.shape)
    loc = dof[e].reshape(len(e), 24)
    ke = np.zeros((len(e), 24, 24))
    for b, w in strains(x, e):
        ke += ((b.swapaxes(1, 2) @ D[p]) @ b) * w[:, None, None]
    K = coo_matrix(
        (ke.ravel(), (loc.repeat(24, axis=1).ravel(), np.tile(loc, 24).ravel())),
        shape=(len(labels),) * 2,
    ).tocsc()
    F = np.zeros((len(labels), 3))
    F[dof[end[0]]] = np.eye(3)
    U = np.vstack(
        [np.zeros((1, 3)), splu(K[1:, 1:], permc_spec="MMD_AT_PLUS_A").solve(F[1:])]
    )
    assert abs((K @ U - F)[1:]).max() < 1e-7
    stiff = 1 / np.diag(U[dof[end[0]]])
    stress = []
    for b, w in strains(x, e):
        stress.append(D[p] @ (b @ U[loc]))
    return stiff, np.concatenate(stress), np.tile(p, 8)


def evaluate(d, mat, R=9, n=16):
    stiff, S, part = local(mat, R, n)
    rows = []
    for r in d.itertuples():
        fx = np.hypot(r.tx, r.tz)
        f = np.array([fx, r.ty, -r.axial])
        a = S @ f
        w = a[part == 2]

        def vm(q):
            return np.sqrt(
                1.5 * ((q[:, :3] - q[:, :3].mean(1, keepdims=True)) ** 2).sum(1)
                + 3 * (q[:, 3:] ** 2).sum(1)
            ).max()

        rows.append(
            dict(
                case=r.case,
                label=r.label,
                row=r.row,
                R=R,
                n=n,
                material=mat,
                kL=stiff[0],
                kR=stiff[1],
                kT=stiff[2],
                insert_vm=vm(a[part == 1]),
                screw_vm=vm(a[part == 0]),
                transverse_tension=w[:, 1:3].max(),
                compression=-w[:, 1:3].min(),
                interface_shear=np.linalg.norm(w[:, 4:6], axis=1).max(),
            )
        )
    return rows
