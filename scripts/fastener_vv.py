"""Regenerate local specimen results, keeping raw solver outputs separate."""

import json
from pathlib import Path
import pandas as pd
import numpy as np
from src.fastener import coupon
from src.solve import run
from src.post import dat

OUT = Path("docs/fastener_results")
RAW = Path("results/fastener_vv")


def solve(key, body):
    p = RAW / key
    p.mkdir(parents=True, exist_ok=True)
    (p / "main.inp").write_text(body)
    run(p)
    log = (p / "solver.log").read_text(errors="replace")
    meta = json.loads((p / "done.json").read_text())
    return list(dat(p / "main.dat")), dict(
        version=next(
            x.strip() for x in log.splitlines() if "CalculiX Version" in x
        ).split(",")[0],
        actual_nlgeom="Nonlinear geometric effects are taken into account" in log,
        sha=meta["sha"],
        seconds=meta["seconds"],
        peak_RSS_bytes=meta["peakRSS"],
    )


def patches():
    rows = []
    cases = [
        (m, g, 200, True, True)
        for m in [0, 0.2, 0.4, 0.6]
        for g in [0, 0.05, 0.1, 0.2, 0.3, 0.5]
    ]
    cases += [(0, g, 200, True, False) for g in [0, 0.05, 0.1, 0.2, 0.3, 0.5]]
    cases += [(0, 0, 200, False, c) for c in (True, False)]
    cases += [(0.2, 0, p, True, True) for p in [0, 50, 100, 400]]
    for mu, g, p, n, c in cases:
        key = f"patch_{mu}_{g}_{p}_{n}_{c}"
        try:
            fields, info = solve(key, coupon(mu, g, p, n, c))
        except RuntimeError as e:
            if "cutbacks" not in str(e) and "increment size smaller" not in str(e):
                raise
            rows.append(
                dict(
                    case=key,
                    model="surface" if c else "spring",
                    mu=mu,
                    gap_mm=g,
                    clamp_N=p,
                    requested_nlgeom=n,
                    step="NONCONVERGENCE",
                )
            )
            continue
        assert len(fields) == 8
        for i, step in enumerate(["clamp", "gravity", "shear", "release"]):
            u, r = fields[2 * i : 2 * i + 2]
            assert np.array_equal(u[:, 0], np.arange(1, 17))
            slip, _, closure = (u[8:12, 1:] - u[4:8, 1:]).mean(axis=0)
            v = 40 if i == 2 else 0
            weight = (600 * 7.85e-9 + 1600 * 5.95e-10) * 9810 if i else 0
            err = np.linalg.norm(r[:4, 1:].sum(axis=0) + [v, 0, -p - weight])
            normal = p + (600 * 7.85e-9 * 9810 if i else 0) + 2000 * closure
            rows.append(
                dict(
                    case=key,
                    model="surface" if c else "spring",
                    mu=mu,
                    gap_mm=g,
                    clamp_N=p,
                    requested_nlgeom=n,
                    step=step,
                    slip_mm=slip,
                    closure_mm=-closure,
                    normal_inferred_N=normal,
                    normal_reference_N=max(p - 2000 * g, 0) / 2 if i == 0 else None,
                    shear_inferred_N=v - 1000 * slip,
                    reaction_error_N=err,
                    **info,
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "contact.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    patches()


def screws():
    from src.fastener import screw

    rows = []
    for model in ("J2", "J3", "J4"):
        for n, h in [(12, 0.5), (16, 0.25), (24, 0.125)]:
            body, xyz, count = screw(model, n, h)
            (u, r), info = solve(f"{model}_{n}", body)
            reactions = r[:, 1:]
            assert len(reactions) == len(xyz)
            ux, uy, uz = u[:, 1:].mean(axis=0)
            moment = np.cross(xyz, reactions).sum(axis=0)
            rows.append(
                dict(
                    model=model,
                    divisions=n if model != "J2" else 0,
                    dz_mm=h,
                    elements=count,
                    ux_mm=ux,
                    uy_mm=uy,
                    uz_mm=uz,
                    residual_N=np.linalg.norm(reactions.sum(axis=0) + [40, 0, 60]),
                    residual_Nmm=np.linalg.norm(moment + [0, 880, 0]),
                    **info,
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "screws.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    screws()


def cad():
    import yaml
    from src.fastener import bracket, clearances

    rows = []
    for variant in ["v03_6100", "v03"]:
        cfg = Path("variants") / variant / "config"
        plate = yaml.safe_load((cfg / "geometry.yaml").read_text())["plate"]
        stations = yaml.safe_load((cfg / "study.yaml").read_text())["cad_screws"][
            "stations"
        ]
        for a in plate["angles"]:
            for radius in [3, 6, 9]:
                args = (a, radius, plate["t"], plate["L"], stations)
                row = clearances(*args)
                row["variant"] = variant
                if radius == 3:
                    row["steel_mm3"] = bracket(
                        OUT / f"{variant}_{a}_R{radius}.step", *args
                    )
                rows.append(row)
    pd.DataFrame(rows).to_csv(OUT / "fit.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    cad()
