"""Convert zeroed readings to separate stiffness estimates and measured gap profiles."""

import argparse, json
from pathlib import Path
import pandas as pd
import numpy as np
from src.calibrate import fit
from src.wood import library


def labels():
    for end, wood in [("Upper", "Oak"), ("Lower", "Bottom")]:
        for side in "LR":
            for depth in ("Front", "Rear"):
                for part in [wood, "Side" + side]:
                    yield end + side + depth + "_" + part


def template(root):
    root.mkdir(exist_ok=True, parents=True)
    rows = []
    for kind in ["Oak", "Rubber", "Upper80", "Lower100"]:
        for split in ["cal", "val"]:
            for sample in range(1, 4):
                for step in range(1, 6):
                    rows.append(
                        dict(
                            group=kind,
                            specimen=f"{kind}-{split}-{sample}",
                            split=split,
                            step=step,
                            load_N=None,
                            net_response=None,
                            u_load_N=None,
                            u_response=None,
                            span_mm=600,
                            width_mm=60,
                            height_mm=30,
                            arm_mm=200,
                        )
                    )
    for name, table in [
        ("elastic", rows),
        (
            "seats",
            [
                dict(
                    label=l,
                    station_mm=q,
                    depth_mm=None,
                    steel_mm=None,
                    assembled_gap_mm=None,
                )
                for l in labels()
                for q in [12, 50, 88]
            ],
        ),
    ]:
        pd.DataFrame(table).to_csv(
            root / (name + ".csv"), index=False, mode="x", encoding="utf-8-sig"
        )


def profiles(d):
    if not set(d.label) <= set(labels()) or d.duplicated(["label", "station_mm"]).any():
        raise ValueError("invalid seat ID")
    profiles = {}
    for name, t in d.groupby("label"):
        t = t.sort_values("station_mm")
        if t.station_mm.tolist() != [12, 50, 88]:
            raise ValueError(name)
        v = t.assembled_gap_mm.to_numpy(float)
        if not np.isfinite(v).all() or min(v) < 0:
            raise ValueError(name)
        profiles[name] = v.tolist()
    return profiles


def convert(root):
    params = {"distribution": {"radius": 4.5}, "wood_factor": {}}
    t = pd.read_csv(root / "elastic.csv").dropna(
        subset=["load_N", "net_response", "u_load_N", "u_response"], how="all"
    )
    rows = []
    for name, g in t.groupby("group"):
        if name not in ("Oak", "Rubber", "Upper80", "Lower100"):
            raise ValueError(name)
        mode = "wood" if name in ("Oak", "Rubber") else "rotation"
        a = fit(g.assign(test=mode, response=g.net_response)).iloc[0].to_dict()
        rows.append(dict(group=name, **a))
        if mode == "wood":
            params["wood_factor"][name] = a["estimate"] / library()[name]["EL"]["value"]
    d = pd.read_csv(root / "seats.csv")
    if d.depth_mm.notna().any() or d.steel_mm.notna().any():
        d["recess_minus_steel_mm"] = d.depth_mm - d.steel_mm
        d.to_csv(root / "depth_check.csv", index=False)
    if d.assembled_gap_mm.notna().any():
        if set(d.label) != set(labels()):
            raise ValueError("need 16 seat profiles")
        params["seat_gaps"] = profiles(d)
    if not rows and not params.get("seat_gaps"):
        raise ValueError("no stiffness or installed clearance readings")
    pd.DataFrame(rows).to_csv(root / "estimates.csv", index=False)
    (root / "inputs.json").write_text(json.dumps(params, indent=2, allow_nan=False))
    return params


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--template", action="store_true")
    p.add_argument("--solve", action="store_true")
    a = p.parse_args()
    if a.template:
        template(a.folder)
    else:
        params = convert(a.folder)
        if a.solve:
            from src.jobs import prepare, compute
            from src.vv import row, report

            if not params["wood_factor"] and "seat_gaps" not in params:
                raise ValueError("rotation is validation only")
            b = prepare("v03_6100", "fine", "orthotropic", ["LC04"], params)
            compute(b, "fine", "joint", "LC04")
            report([row(b, "LC04", "bench")], a.folder / "analysis")
