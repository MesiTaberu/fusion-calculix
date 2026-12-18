"""Affine reproducing, tributary-area weighted screw seats (J1)."""

import numpy as np


def fit(x, area, center, radius):
    q = x - center
    dist = np.linalg.norm(q, axis=1)
    if radius <= 0:
        raise ValueError("seat radius")
    ids = np.argsort(dist)[: max(8, int((dist < radius * 2).sum()))]
    r = max(radius, dist[ids[5]] * 0.65)
    weight = area[ids] * np.exp(-((dist[ids] / r) ** 2))
    A = np.column_stack((np.ones(len(ids)), q[ids] / r))
    B = A.T * weight
    w = np.linalg.pinv(B @ A, rcond=1e-11)[0] @ B
    if abs(w.sum() - 1) > 1e-8 or np.linalg.norm(w @ q[ids]) > 1e-6:
        raise ValueError("seat cannot reproduce rigid translation and rotation")
    return ids, w


def equation(lines, ref, nodes, weights):
    for axis in (1, 2, 3):
        terms = [f"{ref+1},{axis},1."] + [
            f"{i+1},{axis},{-v:.13g}" for i, v in zip(nodes, weights)
        ]
        lines.extend(["*EQUATION", str(len(terms))])
        for j in range(0, len(terms), 4):
            lines.append(",".join(terms[j : j + 4]))
