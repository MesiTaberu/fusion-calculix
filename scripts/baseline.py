"""Reproduce the published Windows study with one mesh per geometry and level."""

from src.matrix import DEFAULT, MATS, FACTORS, collect, publish, export
from pathlib import Path
import time


def baseline():
    for v in ["v02", "v03"]:
        for m in MATS:
            yield v, "fine", m, DEFAULT, {}, ["fixed"] + (
                ["joint"] if v == "v03" and m == "orthotropic" else []
            )
    yield "v02", "fine", "isotropic", DEFAULT[1:4], {}, ["joint"]
    yield "v02", "fine", "orthotropic", ["LC02", "LC04", "LC05", "LC06", "LC07"], {}, [
        "joint"
    ]
    yield "v03", "fine", "transverse", DEFAULT, {}, ["fixed"]
    for l in ["coarse", "medium"]:
        yield "v03", l, "orthotropic", ["LC04"], {}, ["fixed", "joint"]
    for k, values in FACTORS.items():
        for val in values:
            yield "v03", "coarse", "orthotropic", ["LC04"], {k: val}, ["joint"]
    yield "v03", "fine", "orthotropic", ["LC08", "LC09", "LC10", "LC11"], {}, [
        "fixed",
        "joint",
    ]


if __name__ == "__main__":
    start = time.monotonic()
    rows = []
    for spec in baseline():
        print(spec, flush=True)
        rows.extend(collect(spec))
    from src.jobs import prepare
    from src.metrics import extract

    base = prepare("v03", "fine", "isotropic", DEFAULT, {})
    for c in DEFAULT[1:]:
        from src.jobs import compute

        hit = compute(base, "fine", "joint", c)
        folder = base / "results/fine/joint" / c
        for r in extract(base, "fine", "v03", folder):
            rows.append(
                dict(
                    r,
                    variant="v03",
                    mesh="fine",
                    material="isotropic",
                    connection="joint",
                    study_id="base",
                    folder=str(folder),
                    job=base.name,
                    reused=hit,
                    oak="isotropic",
                    rubber="isotropic",
                )
            )
    out = Path("results/baseline")
    publish(rows, out, start)
    export(
        [
            r
            for r in rows
            if r["variant"] == "v03" and r["case"] == "LC04" and r["mesh"] == "fine"
        ],
        out,
    )
