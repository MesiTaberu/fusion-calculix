"""Audit straight-sided C3D10s and unaveraged integration-point tensors."""

from itertools import combinations, permutations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .post import vm
from .interfaces import interfaces

PAIRS = list(combinations(range(4), 2))
CCX = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
GP = np.eye(4) / np.sqrt(5) + (1 - 1 / np.sqrt(5)) / 4


def tensors(s):
    return s[..., [[0, 3, 4], [3, 1, 5], [4, 5, 2]]]


def metrics(x, e):
    v = x[e[:, :4]]
    J = np.linalg.det(v[:, 1:] - v[:, :1])
    edges = np.array([np.linalg.norm(v[:, a] - v[:, b], axis=1) for a, b in PAIRS]).T
    if (J <= 0).any():
        raise ValueError("Inverted tetrahedron")
    if any(
        abs(x[e[:, j + 4]] - (v[:, a] + v[:, b]) / 2).max() > 1e-5
        for j, (a, b) in enumerate(CCX)
    ):
        raise ValueError("Curved edge: affine formulas inapplicable")
    products = []
    normals = []
    for i in range(4):
        other = [j for j in range(4) if i != j]
        products.append(np.linalg.norm(v[:, other] - v[:, i : i + 1], axis=2).prod(1))
        a, b, c = other
        normals.append((-1) ** i * np.cross(v[:, b] - v[:, a], v[:, c] - v[:, a]))
    normals = np.array(normals)
    norm = np.linalg.norm(normals, axis=2)
    normals /= norm[:, :, None]
    angles = np.degrees(
        np.arccos(
            np.clip([-np.sum(normals[i] * normals[j], axis=1) for i, j in PAIRS], -1, 1)
        )
    )
    r = J / norm.sum(0)
    ideal = np.degrees(np.arccos(1 / 3))
    return dict(
        jacobian=J,
        vol=J / 6,
        scaled_J=np.sqrt(2) * J / np.max(products, axis=0),
        aspect=edges.max(1) / np.sqrt(24) / r,
        skew=np.maximum(
            (angles.max(0) - ideal) / (180 - ideal), 1 - angles.min(0) / ideal
        ),
        edge_min=edges.min(1),
        edge_max=edges.max(1),
        min_angle=angles.min(0),
        max_angle=angles.max(0),
    )


def gauss_order(x, e, u, s, E, nu):
    """Recover ccx GP order independently from Hooke law for uniform steel."""
    v = x[e[:, :4]]
    # dL_i/dx for the parent barycentric coordinates
    grad = np.linalg.inv(np.concatenate([v, np.ones((*v.shape[:2], 1))], axis=-1))[
        :, :3, :
    ]
    calculated = []
    for l in GP:
        D = np.concatenate(
            [
                grad * (4 * l - 1),
                np.stack(
                    [4 * (l[i] * grad[:, :, j] + l[j] * grad[:, :, i]) for i, j in CCX],
                    axis=-1,
                ),
            ],
            axis=2,
        )
        g = D @ u[e]
        eps = 0.5 * (g + g.transpose(0, 2, 1))
        calculated.append(
            (
                eps
                + nu
                / (1 - 2 * nu)
                * np.trace(eps, axis1=1, axis2=2)[:, None, None]
                * np.eye(3)
            )
            * E
            / (1 + nu)
        )
    a = np.stack(calculated, axis=1)
    b = tensors(s)
    cost = ((a[:, :, None] - b[:, None, :]) ** 2).sum(axis=(0, 3, 4))
    err, order = min(
        (sum(cost[i, j] for i, j in enumerate(o)), o) for o in permutations(range(4))
    )
    error = np.sqrt(err / np.sum(b * b))
    if error > 0.05:
        raise ValueError(f"Steel tensor check failed {error:g}")
    return np.argsort(order), error


def percentile(data, w, p):
    idx = np.argsort(data)
    return data[idx][np.searchsorted(np.cumsum(w[idx]), w.sum() * p / 100)]


def lines(vertices, stress, normal, anchor, along, thick, length_mm, width):
    """Clip rays to tetrahedra; integrate linear sigma_ss and bending exactly."""
    A = np.linalg.inv(
        np.concatenate([vertices, np.ones((*vertices.shape[:2], 1))], axis=2)
    )
    B = np.r_[normal, 0] @ A
    for loc in np.linspace(
        max(1.3 * thick, 0.09 * length_mm) + 0.123, length_mm - 0.873, 13
    ):
        for dy in width * np.array([-0.43, -0.21, 0.008, 0.21, 0.43]):
            start = anchor + loc * along + [0, dy, 0]
            W = np.r_[start, 1] @ A
            cuts = -W / np.where(abs(B) > 1e-10, B, 1)
            lo = np.maximum(0, np.where(B > 1e-10, cuts, -np.inf).max(1))
            hi = np.minimum(thick, np.where(B < -1e-10, cuts, np.inf).min(1))
            ids = np.where(
                (hi > lo + 1e-8) & ~np.any((abs(B) <= 1e-10) & (W < -1e-8), axis=1)
            )[0]
            length = hi[ids] - lo[ids]
            if not np.isclose(length.sum(), thick, atol=1e-5):
                raise ValueError("Discontinuous ray")
            z = np.stack(
                [
                    (lo[ids] + hi[ids]) / 2 + q * length / (2 * np.sqrt(3))
                    for q in [-1, 1]
                ],
                axis=1,
            )
            S = (W[ids, None, :] + z[:, :, None] * B[ids, None, :]) @ stress[
                ids, :, None
            ]
            sigma = S[:, :, 0]
            yield dict(
                q=loc,
                dy=dy,
                layers=len(ids),
                membrane_MPa=(length @ sigma.sum(1)) / 2 / thick,
                bending_MPa=3 * length @ ((z - thick / 2) * sigma).sum(1) / thick**2,
                gradient_MPa_mm=abs((B[ids] * stress[ids]).sum(1)).max(),
                x=start[0],
                y=start[1],
                z=start[2],
            )


def extract(folder, dest):
    folder = Path(folder)
    dest = Path(dest)
    dest.mkdir(exist_ok=True, parents=True)
    meta = json.loads((folder.parents[3] / "input.json").read_text())["settings"]
    if any(meta["loads"]["cases"][folder.name]["F"][:2]):
        raise ValueError("Vertical cases only")
    m = np.load(folder / "split.npz")
    sol = np.load(folder / (folder.name + ".npz"))
    x, e, p, names = [m[k] for k in ("x", "e", "p", "names")]
    u, ip = sol["u"], sol["ip"]
    v = x[e[:, :4]]
    q = metrics(x, e)
    q["SICN"] = np.load(folder.parents[1] / "mesh.npz")["quality"]
    rows = []
    peaks = []
    profiles = []
    steel = np.array([n.startswith(("Lower", "Upper")) for n in names])[p]
    # Read elastic data from the exact job input deck
    mat = (
        (folder / "materials.inp")
        .read_text()
        .upper()
        .split("NAME=STEEL")[1]
        .split("*ELASTIC")[1]
        .splitlines()[1]
        .split(",")
    )
    order, err = gauss_order(x, e[steel], u, ip[steel], float(mat[0]), float(mat[1]))
    locations = GP[order] @ v
    sigma = tensors(ip)
    eig = np.linalg.eigvalsh(sigma)
    fields = dict(VM=vm(ip), principal1=eig[:, :, 2], principal3=eig[:, :, 0])
    for j in [*range(len(names)), None]:
        ids = (p == j) if j is not None else steel
        name = names[j] if j is not None else "AllSteel"
        for k, y in q.items():
            idx = np.flatnonzero(ids)
            bad = idx[
                (
                    np.argmax(y[ids])
                    if k in ["skew", "aspect", "edge_max", "max_angle"]
                    else np.argmin(y[ids])
                )
            ]
            rows.append(
                dict(
                    part=name,
                    metric=k,
                    minimum=y[ids].min(),
                    p05=np.percentile(y[ids], 5),
                    median=np.median(y[ids]),
                    p95=np.percentile(y[ids], 95),
                    maximum=y[ids].max(),
                    element=bad + 1,
                    **dict(zip("xyz", v[bad].mean(0))),
                )
            )
        for k, values in fields.items():
            y = values[ids].ravel()
            w = np.repeat(q["vol"][ids] / 4, 4)
            i = np.argmin(y) if k == "principal3" else np.argmax(y)
            element = np.flatnonzero(ids)[i // 4]
            peaks.append(
                dict(
                    part=name,
                    field=k,
                    minimum=y.min(),
                    maximum=y.max(),
                    volume_mean=np.average(y, weights=w),
                    p95=percentile(y, w, 95),
                    p99=percentile(y, w, 99),
                    element=element + 1,
                    ip=i % 4 + 1,
                    **dict(zip("xyz", locations[element, i % 4])),
                    frac_over_half_peak=w[abs(y) > 0.5 * abs(y[i])].sum() / w.sum(),
                )
            )
    for i, j, N, base, a in interfaces(x, e, p, names, meta["geometry"]):
        if a is None:
            continue
        s = np.linalg.inv(GP[order]) @ (a @ sigma[p == i] @ a).T
        plate = meta["geometry"]["plate"]
        for d in lines(v[p == i], s.T, N, base, a, plate["t"], plate["L"], plate["b"]):
            profiles.append(dict(part=names[i], interface=names[j], **d))
    cp = pd.read_csv(folder / "contact.csv")
    cp["closed_area"] = cp.area * (cp.pressure > 0)
    cp["force_N"] = cp.area * cp.pressure
    agg = cp.groupby("label").agg(
        area_mm2=("area", "sum"),
        closed_mm2=("closed_area", "sum"),
        force_N=("force_N", "sum"),
        peak_MPa=("pressure", "max"),
        max_gap=("gap", "max"),
        min_gap=("gap", "min"),
    )
    agg["fraction"] = agg.closed_mm2 / agg.area_mm2
    agg.to_csv(dest / "contact.csv")
    for name, r in [("quality", rows), ("stress", peaks), ("profiles", profiles)]:
        pd.DataFrame(r).to_csv(dest / (name + ".csv"), index=False, float_format="%.9g")
    info = dict(
        hooke_rel_L2=err,
        ccx_order=(order + 1).tolist(),
        layers=[
            int(t) for t in np.percentile([d["layers"] for d in profiles], [0, 50, 100])
        ],
        negative_J=int(sum(q["jacobian"] <= 0)),
        low_sicn=int(sum(q["SICN"] < 0.3)),
    )
    (dest / "audit.json").write_text(json.dumps(info, indent=2))
    return q, fields, locations, info
