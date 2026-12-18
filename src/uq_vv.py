"""Screen an additive OFAT response surface. No reliability claim."""

from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from scipy.stats import qmc

BASE = dict(E=1.0, screw=1.0, contact=20.0, gap=0.0)
METRICS = (
    "max_norm top_mm rotation_deg steel_ip_vm pull_N shear_N opening pressure".split()
)


def read_job(folder):
    d = json.loads((folder / "input.json").read_text())
    s = d["settings"]
    a = s["study"]
    j = a["screw"]
    (p,) = folder.glob("results/*/joint/LC04/metrics.json")
    r = json.loads(p.read_text())["rows"][0]
    if (
        not np.isclose(j["axial"], 2 * j["shear"])
        or s["geometry"]["swap_all"]
        or not np.allclose(
            [r["fx"], r["fy"], r["fz"], r["load_x"], r["load_y"]],
            [0, 0, -1000, 0, -225],
            atol=0.5,
        )
    ):
        raise ValueError(folder)
    return dict(
        job=folder.name,
        step=d["shape"]["step"],
        mesh=d["shape"]["level"],
        E=s["geometry"]["modulus_factor"],
        screw=j["axial"] / 2000.0,
        contact=j["compression_N_mm3"],
        gap=a["gap_mm"],
        **{k: r[k] for k in METRICS},
    )


def study(df, n=4096, seed=42):
    if (
        df.step.nunique() != 1
        or df.mesh.nunique() != 1
        or not np.isfinite(df[[*BASE, *METRICS]]).all().all()
    ):
        raise ValueError("Require one geometry and mesh, finite values")
    mask = df[list(BASE)].ne(pd.Series(BASE))
    (baseline,) = np.flatnonzero(mask.sum(axis=1) == 0)
    y0 = df[METRICS].iloc[baseline].values.astype(float)
    lhs = qmc.LatinHypercube(d=len(BASE), seed=seed).random(n)
    rng = np.random.default_rng(seed)
    hold = mask.sum(axis=1) > 1
    predict = np.tile(y0, (hold.sum(), 1))
    contributions = []
    effects = []
    for i, k in enumerate(BASE):
        sub = df[~mask.drop(columns=k).any(axis=1)].sort_values(k)
        x = sub[k].values
        y = sub[METRICS].values - y0
        if len(x) < 2 or min(np.diff(x)) <= 0:
            raise ValueError(k)

        def response(z):
            if (z < x[0]).any() or (z > x[-1]).any():
                raise ValueError("Outside training range")
            return np.column_stack([np.interp(z, x, v) for v in y.T])

        predict += response(df.loc[hold, k].values)
        contributions.append(response(x[0] + np.ptp(x) * lhs[:, i]))
        # Additive model: Morris trajectories have context-independent steps.
        start = rng.integers(0, 3, size=256) / 5
        z = x[0] + np.ptp(x) * start
        end = x[0] + np.ptp(x) * (start + 0.6)
        effects.append((response(end) - response(z)) / 0.6)
    samples = y0 + np.sum(contributions, axis=0)
    variance = np.var(contributions, axis=1)
    ratios = np.divide(
        variance,
        variance.sum(axis=0),
        out=np.zeros_like(variance),
        where=variance.sum(axis=0) > 0,
    )
    rows = []
    for i, k in enumerate(BASE):
        for j, m in enumerate(METRICS):
            e = effects[i][:, j]
            rows.append(
                dict(
                    metric=m,
                    parameter=k,
                    morris_mu=e.mean(),
                    morris_abs=abs(e).mean(),
                    morris_sd=e.std(),
                    sobol_first=ratios[i, j],
                    sobol_total=ratios[i, j],
                )
            )
    quant = pd.DataFrame(
        np.percentile(samples, [5, 50, 95], axis=0).T,
        index=METRICS,
        columns=["p05", "p50", "p95"],
    )
    quant["min"] = samples.min(axis=0)
    quant["max"] = samples.max(axis=0)
    quant["mean"] = samples.mean(axis=0)
    quant["std"] = samples.std(axis=0)
    check = []
    for i, (_, row) in enumerate(df[hold].iterrows()):
        for j, m in enumerate(METRICS):
            check.append(
                dict(
                    job=row.job,
                    metric=m,
                    fem=row[m],
                    predicted=predict[i, j],
                    error=predict[i, j] - row[m],
                    error_pct=(
                        100 * (predict[i, j] - row[m]) / row[m] if row[m] else None
                    ),
                )
            )
    return (
        quant.rename_axis("metric").reset_index(),
        pd.DataFrame(rows),
        pd.DataFrame(check),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("jobs", nargs="+")
    a = p.parse_args()
    if len(a.jobs) == 1 and a.jobs[0].endswith(".csv"):
        df = pd.read_csv(a.jobs[0])
    else:
        df = pd.DataFrame([read_job(Path(f)) for f in a.jobs])
    results = study(df)
    a.output.mkdir(exist_ok=True, parents=True)
    for name, data in zip(
        ("design", "quantiles", "sensitivity", "check"), (df, *results)
    ):
        if not data.empty:
            data.to_csv(a.output / f"{name}.csv", index=False, float_format="%.12g")
