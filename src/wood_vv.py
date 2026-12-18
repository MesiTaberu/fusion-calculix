"""Wood IP diagnostics, in MPa and engineering strains. Requires global stress."""

from pathlib import Path
import argparse

import numpy as np
import pandas as pd
import yaml

from .wood import axes, compliance


def local_stress(global6, q):
    tensor = global6[..., [0, 3, 4, 3, 1, 5, 4, 5, 2]].reshape(-1, 3, 3)
    s = q @ tensor @ q.T
    return s[:, [0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]


def indices(s, strain, limits):
    """Positive magnitudes, order L,R,T (tension then compression), LR,LT,RT."""

    def ratios(a, key):
        lim = np.asarray(limits[key], float)
        if lim.shape != (9,) or not np.isfinite(lim).all() or (lim <= 0).any():
            raise ValueError(key)
        normal = a[:, :3]
        shear = a[:, 3:] / lim[6:]
        return normal / lim[:3], normal / lim[3:6], shear

    def maximum(t, c, h):
        return np.column_stack([t, -c, abs(h)]).max(axis=1)

    t, c, h = ratios(s, "stress")
    return dict(
        max_stress=maximum(t, c, h),
        max_strain=maximum(*ratios(strain, "strain")),
        tsai_wu_zero_cross=(t - c + t * c + h * h).sum(axis=1),
    )


def extract(job, case="LC04", limits=None, strip_mm=40):
    p = Path(job)
    if not (p / "split.npz").exists():
        (p,) = p.glob(f"results/*/joint/{case}")
    mat = (p / "materials.inp").read_text().splitlines()
    ori = (p / "orientations.inp").read_text().splitlines()
    d = np.load(p / "split.npz")
    ip = np.load(p / f"{case}.npz")["ip"]
    if ip.shape != (len(d["p"]), 4, 6) or not np.isfinite(ip).all() or strip_mm <= 0:
        raise ValueError("invalid C3D10 data")
    rows = []
    for part in ("Oak", "Bottom", "SideL", "SideR"):
        ix = np.flatnonzero(d["p"] == list(d["names"]).index(part))
        kind = "Oak" if part == "Oak" else "Rubber"
        i = mat.index("*MATERIAL,NAME=" + kind)
        if "ENGINEERING CONSTANTS" not in mat[i + 3]:
            raise ValueError("orthotropic deck required")
        values = np.fromstring(mat[i + 4] + "," + mat[i + 5], sep=",")
        i = ori.index("*ORIENTATION,NAME=G" + part)
        a = np.fromstring(ori[i + 1], sep=",")
        y = d["x"][d["e"][ix, :4], 1].mean(axis=1)
        alt = np.repeat(np.floor(-y / strip_mm).astype(int) % 2 == 1, 4)
        for layup in ("homogeneous", "alternate_RT_same_stress"):
            s = local_stress(ip[ix], axes(a[:3], a[3:]))
            if layup != "homogeneous":
                s[alt] = local_stress(ip[ix], axes(a[:3], a[3:], True))[alt]
            strain = s @ compliance(values)
            row = dict(
                job=p.parents[3].name,
                case=case,
                part=part,
                layup=layup,
                allowables="NOT EVALUATED",
                points=len(s),
            )
            for prefix, field in (("MPa", s), ("strain", strain)):
                for j, col in enumerate(("L", "R", "T", "LR", "LT", "RT")):
                    for key, f in (("min", np.min), ("max", np.max)):
                        row[f"{prefix}_{col}_{key}"] = f(field[:, j])
            if limits and kind in limits:
                for k, v in indices(s, strain, limits[kind]).items():
                    row[k] = v.max()
                    row[k + "_element"] = ix[v.argmax() // 4] + 1
                    row[k + "_ip"] = v.argmax() % 4 + 1
                row["allowables"] = "SCREEN ONLY"
            rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("job", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--case", default="LC04")
    a.add_argument("--limits", type=Path)
    opts = a.parse_args()
    extract(
        opts.job,
        opts.case,
        yaml.safe_load(opts.limits.read_text()) if opts.limits else None,
    ).to_csv(opts.output, index=False, float_format="%.8g")
