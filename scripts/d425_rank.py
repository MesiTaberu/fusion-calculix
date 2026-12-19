import pandas as pd, numpy as np
from src.d425_local import evaluate
from src.d4_seat import model
from scripts.d425 import root
import sys


def report(mode="screen", factor="1", only=None):
    solve = model(4, 8.5)
    rows = []
    local = []
    screws = []
    for f in sorted(root.glob(f"Y*/{mode}_{factor}.csv")):
        if only and f.parent.name != only:
            continue
        for r in pd.read_csv(f).itertuples():
            d = pd.read_csv(f.with_name(f.stem + "_" + r.case + ".csv"))
            assert len(d) == 48
            d["case"] = r.case
            d["design"] = f.parent.name
            screws.append(d)
            a = d.loc[d.axial.idxmax()]
            cp, _ = solve(a.axial, a.shear, 1e6)
            y, z = r.y, r.q
            s = 14 / 57
            rows.append(
                dict(
                    design=f.parent.name,
                    case=r.case,
                    root_edge=24 - s * 17 - y * np.sqrt(1 - s * s) - 5,
                    tip_edge=24 - s * (z - 8) - 5,
                    nut_clear=2 * y - 11,
                    T=r.pull_N,
                    V=r.shear_N,
                    uz=r.uz_abs,
                    U=r.max_norm,
                    rotation=r.rotation_deg,
                    steel=r.steel_ip_vm,
                    seat=cp["pressure"],
                    contact=cp["contact_pct"],
                    seat_mean=cp["mean"],
                    force_err=r.force_error,
                    moment_err=r.moment_error,
                )
            )
    assert rows
    screws = pd.concat(screws)
    for mat, is_oak in [("Oak", True), ("Rubber", False)]:
        d = screws[screws.label.str.endswith("Oak") == is_oak]
        for k, group in d.groupby("design"):
            vals = evaluate(group, mat)
            local.extend([dict(**v, design=k) for v in vals])
    prefix = root / f"{mode}_{factor}"
    pd.DataFrame(local).to_csv(str(prefix) + "_local.csv", index=False)
    d = pd.DataFrame(rows).merge(
        pd.DataFrame(local)
        .groupby(["design", "case"])[
            [
                "insert_vm",
                "screw_vm",
                "transverse_tension",
                "interface_shear",
                "compression",
            ]
        ]
        .max()
        .reset_index()
    )
    d.to_csv(str(prefix) + "_results.csv", index=False)
    print(
        d[
            [
                "design",
                "case",
                "T",
                "V",
                "uz",
                "U",
                "steel",
                "seat",
                "insert_vm",
                "transverse_tension",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    if mode in ("screen", "fine") and factor == "1":
        assert len(d) == 12 and d.groupby("design").size().nunique() == 1
        weights = dict(
            T=0.18,
            V=0.08,
            uz=0.05,
            U=0.12,
            steel=0.10,
            seat=0.08,
            insert_vm=0.08,
            transverse_tension=0.10,
            interface_shear=0.06,
            compression=0.05,
        )
        scores = sum(
            w * d[k] / d.groupby("case")[k].transform("min") for k, w in weights.items()
        )
        d["score"] = scores / sum(weights.values())
        g = d.groupby("design").score.mean().sort_values()
        g.to_csv(root / f"{mode}_ranking.csv")
        print(g)


if __name__ == "__main__":
    report(*sys.argv[1:])
