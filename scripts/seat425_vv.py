"""One-way force transfer to a frictionless countersink coupon, N and mm."""
from pathlib import Path
import pandas as pd
import yaml
from src.d4_seat import model, cfg
import matplotlib.pyplot as plt

out = Path("docs/results/seat425_vv")


def run():
    out.mkdir(parents=True, exist_ok=True)
    plate = yaml.safe_load(Path("variants/d425/config/geometry.yaml").read_text())["plate"]
    assert (plate["t"], plate["hole"], plate["sink"]) == (6, 5.5, 10)
    targets, rows, checks = [], [], []
    for case in ("D_LC04", "A_LC05_slack", "A_LC05_cap"):
        d = pd.read_csv(out.parent / "d425" / (case + "_fasteners.csv"))
        assert len(d) == 48
        d["case"] = case
        d["cone_margin_N"] = d.axial - d.shear
        checks.append(d[["case", "label", "row", "axial", "shear", "cone_margin_N"]])
        for mode in ["axial", "shear"]:
            a = d.loc[d[mode].idxmax()]
            assert a.cone_margin_N > 0
            targets.append((case, mode, a))
    pd.concat(checks).to_csv(out / "cone.csv", index=False)
    fig, axes = plt.subplots(3, 2, figsize=(8, 10), layout="constrained")
    for n, radius in [(n, cfg["radius"]) for n in cfg["levels"]] + [(4, 7.5)]:
        calc = model(n, radius)
        for ax, (case, mode, a) in zip(axes.flat, targets):
            for factor in ([1, .25, 4] if n == 4 and radius == cfg["radius"] else [1]):
                result, field = calc(a.axial, a.shear, cfg["penalty"] * factor)
                result.update(case=case, mode=mode, label=a.label, hole=a.row,
                              axial=a.axial, shear=a.shear)
                rows.append(result)
                print(case, mode, n, radius, factor, result["pressure"], flush=True)
                if n == max(cfg["levels"]):
                    field.to_csv(out / f"{case}_{mode}.csv", index=False)
                    grid = field.pivot(index="depth", columns="angle", values="pressure")
                    im = ax.pcolormesh(grid.columns, grid.index, grid.values,
                                       shading="nearest", vmin=0, vmax=85)
                    ax.set(title=f"{case} / max {mode}", xlabel="Azimuth (deg)",
                           ylabel="Depth (mm)", ylim=(2.25, 0), xlim=(0, 180))
        del calc
    pd.DataFrame(rows).to_csv(out / "summary.csv", index=False)
    fig.colorbar(im, ax=axes, label="Pressure (MPa)", extend="max")
    fig.savefig(out / "pressure.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    run()

