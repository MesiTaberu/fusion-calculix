from pathlib import Path
import numpy as np, pandas as pd, json, zipfile
from src.deck import skin
from src.view import grid, cache

a = Path("results/fine")
d = np.load(a / "mesh.npz")
x = d["x"]
t, p = skin(d["e"], d["p"])
mask = np.all(abs(x[t, 2] - 150) < 1e-5, axis=1)
assert set(d["names"][p[mask]]) == {"Bottom"}
i = np.unique(t[mask])
print(len(i), x[i].min(0), x[i].max(0))
s = (a / "fixed/mesh.inp").read_text().split("*NSET,NSET=FLOOR")[1].split("*")[0]
assert set(int(k) - 1 for k in s.replace(",", " ").split()) == set(i)
assert (a / "fixed/boundary.inp").read_text().strip() == "*BOUNDARY\nFLOOR,1,3"
df = pd.read_csv(a / "fixed/summary.csv")
for case in df.case:
    assert np.max(abs(np.load(a / "fixed" / (case + ".npz"))["u"][i])) == 0
df = df[
    ["case", "uz_abs", "center_z", "center_x", "center_y", "max_norm", "steel_ip_vm"]
].copy()
for case in ["LC02", "LC03", "LC04"]:
    path = a / "joint" / case
    vals = json.loads((path / "summary.json").read_text())
    assert pd.read_csv(path / "active.csv").violation.iloc[-1] < 1e-6
    assert np.max(abs(np.load(path / "solution.npz")["u"][i])) == 0
    df.loc[df.case == case, "joint_uz_mm"] = vals["top_mm"]
    cache(path, case, grid(path, case))
df.to_csv("summary.csv", index=False)
print(df.round(5).to_string(index=False))
with zipfile.ZipFile("cad/OakStand_v02_NoFeet.f3d") as z:
    print(len(z.namelist()))
