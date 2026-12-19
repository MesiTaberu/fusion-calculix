from scripts.d425 import root
from src.d425_local import evaluate
from src.d4_seat import model
import pandas as pd

rows = []
seat = []
calc = model(4, 8.5)
for case in ["LC04", "LC11", "LC05"]:
    d = pd.read_csv(root / "Y9Q61" / f"fine_1_{case}.csv")
    d["case"] = case
    a = d.loc[d.axial.idxmax()]
    for preload in [0, 100, 300]:
        q, _ = calc(a.axial + preload, a.shear, 1e6)
        seat.append(dict(**q, case=case, pre=preload, location=a.label, station=a.row))
    for R, n in [(8, 16), (9, 16), (9, 24)]:
        for name, oak in [("Oak", True), ("Rubber", False)]:
            rows.extend(evaluate(d[d.label.str.endswith("Oak") == oak], name, R, n))
df = pd.DataFrame(rows)
df.to_csv(root / "local_sensitivity.csv", index=False)
pd.DataFrame(seat).to_csv(root / "preload.csv", index=False)
print(
    df.groupby(["case", "R", "n"])[
        ["transverse_tension", "insert_vm", "screw_vm", "compression"]
    ]
    .max()
    .round(3)
)
print(pd.DataFrame(seat)[["case", "pre", "pressure", "contact_pct"]])
