import sys, yaml, shutil
from scripts.diamond import cad
from src import jobs, metrics
import pandas as pd

root = jobs.ROOT / "results/D425"


def run(y, z, mode="screen", factor=1):
    dest = root / f"Y{y}Q{z}"
    if not (dest / "cad/stand.step").exists():
        cad(dest / "cad", 75, 48, 10, 25, y, z, 6, True, 7.8, 14)
        shutil.copytree(
            jobs.ROOT / "variants/d4/config", dest / "config", dirs_exist_ok=True
        )
        for key in ["study", "geometry"]:
            p = dest / "config" / f"{key}.yaml"
            a = yaml.safe_load(p.read_text())
            if key == "study":
                a["cad_screws"].update(stations=[25, 25, z], offsets=[y, -y, 0])
                a["screw"].update(
                    embed=10,
                    insert="E M5x13",
                    machine_screw="M5x16",
                    stiffness_basis="assumed equivalent",
                )
            else:
                a["plate"].update(pilot=7.8, pilot_depth=14)
            p.write_text(yaml.safe_dump(a, sort_keys=False))
    jobs.variant = metrics.variant = lambda name: dest
    cases = ["LC05", "LC11", "LC04"] if mode == "fine" else ["LC05", "LC11"]
    h, b, d = (22, 5, 2.2) if mode == "fine" else (36, 8, 3.8)
    base = jobs.prepare(
        "d425",
        "fine",
        "orthotropic",
        cases,
        dict(
            screw=factor,
            distribution=dict(radius=5.5),
            mesh_override=dict(fine=h, steel_mm=b, hole_mm=d),
        ),
    )
    print(base, flush=True)
    rows = []
    for c in cases:
        jobs.compute(base, "fine", "joint", c)
        f = base / "results/fine/joint" / c
        rows.extend(metrics.extract(base, "fine", "d425", f))
        shutil.copyfile(f / "fasteners.csv", dest / f"{mode}_{factor}_{c}.csv")
        pd.DataFrame(rows).assign(y=y, q=z, job=base.name).to_csv(
            dest / f"{mode}_{factor}.csv", index=False
        )


if __name__ == "__main__":
    run(
        int(sys.argv[1]),
        int(sys.argv[2]),
        sys.argv[3],
        float(sys.argv[4]) if len(sys.argv) > 4 else 1,
    )
