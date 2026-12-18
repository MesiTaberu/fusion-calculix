"""Fit one elastic loading branch per test type, with independent validation."""

from pathlib import Path
import argparse
import numpy as np
import pandas as pd

TYPES = {"wood", "bracket", "pullout", "shear", "rotation", "assembly"}


def fit(table):
    if table.empty or table.isna().any().any() or not set(table.test) <= TYPES:
        raise ValueError("Missing data or unknown test")
    if (
        not set(table.split) <= {"cal", "val"}
        or table.groupby("specimen").split.nunique().max() > 1
    ):
        raise ValueError("Use separate specimens for calibration and validation")
    rows = []
    for test, g in table.groupby("test"):
        x = g.load_N.to_numpy(dtype=float)
        y = g.response.to_numpy(dtype=float)
        uy = g.u_response.to_numpy(dtype=float)
        uf = g.u_load_N.to_numpy(dtype=float)
        span, b, h, arm = (
            g[k].to_numpy(dtype=float)
            for k in ["span_mm", "width_mm", "height_mm", "arm_mm"]
        )
        data = np.array([x, y, uy, uf, span, b, h, arm])
        if not np.isfinite(data).all() or (data[2:] <= 0).any() or (x < 0).any():
            raise ValueError("Invalid inputs")
        unit = "N/mm"
        if test in ("wood", "bracket"):
            x = x * span**3 / (4 * b * h**3)
            uf = uf * span**3 / (4 * b * h**3)
            unit = "MPa"
        elif test == "rotation":
            x = x * arm
            uf = uf * arm
            unit = "N mm/rad"
        cal = g.split.eq("cal").to_numpy()
        if np.unique(x[cal]).size < 3 or not (~cal).any():
            raise ValueError("Need three calibration levels and independent validation")
        c = 0
        for _ in range(25):
            w = 1 / (uy**2 + (c * uf) ** 2)
            denom = np.sum((w * x * x)[cal])
            new = np.sum((w * x * y)[cal]) / denom
            if new <= 0:
                raise ValueError("Nonpositive compliance")
            if np.isclose(new, c, atol=0, rtol=1e-9):
                break
            c = new
        else:
            raise ValueError("Unconverged fit")
        err = c * x - y
        row = dict(
            test=test,
            unit=unit,
            estimate=1 / c,
            u_instrument=1 / (np.sqrt(denom) * c * c),
        )
        for k, subset in [("cal", cal), ("val", ~cal)]:
            row[k + "_n"] = subset.sum()
            row[k + "_rmse"] = np.sqrt(np.mean(err[subset] ** 2))
            row[k + "_bias"] = err[subset].mean()
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fit(pd.read_csv(args.input)).to_csv(args.output, index=False)
