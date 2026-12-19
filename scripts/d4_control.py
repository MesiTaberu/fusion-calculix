"""Sharp, solid D4 control at matching global and nominal steel sizes."""

from src import jobs, metrics
import pandas as pd

jobs.variant = metrics.variant = lambda v: jobs.ROOT / "results/diamond/D4"
cases = ["LC04", "LC11", "LC05"]
base = jobs.prepare(
    "d4",
    "fine",
    "orthotropic",
    cases,
    dict(distribution=dict(radius=4.5), mesh_override=dict(fine=20, steel_mm=4)),
)
rows = []
for c in cases:
    jobs.compute(base, "fine", "joint", c)
    rows.extend(metrics.extract(base, "fine", "d4", base / "results/fine/joint" / c))
    pd.DataFrame(rows).assign(job=base.name).to_csv(
        "results/D4_VV/control.csv", index=False
    )
