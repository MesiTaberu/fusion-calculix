"""Call pinned contact engine after D428 global run, in isolated cache."""

from pathlib import Path
import sys, shutil, pandas as pd

sys.path.insert(0, str(Path.cwd()))
from src import durcycle as dc, durhistory as dh

base = Path(sys.argv[1]).resolve()
load = sys.argv[2] if len(sys.argv) > 2 else "front1000"
low = pd.read_csv(base / "comparison.csv").iloc[0]
import os

mode = os.getenv("CHECK", "native")
out = dc.out = dh.out = dc.CACHE / "native428" / low["hash"] / mode
if mode == "relaxed":
    # Keep the same linearized spring tangents, scale only initial force pairs.
    original = dc.remap

    def scaled(*args):
        rows = original(*args).strip().splitlines()
        return "\n" + "".join(
            f"{i},{j},{0.3 * float(v):.12g}\n"
            for i, j, v in (line.split(",") for line in rows)
        )

    dc.remap = scaled
dh.docs = base / "contact"
dh.docs.mkdir(parents=True, exist_ok=True)
master = out / "A/base"
master.mkdir(exist_ok=True, parents=True)
for name in ["info.json", "split.npz", "contact.csv"]:
    shutil.copyfile(dc.CACHE / "d425" / low["hash"] / name, master / name)
f = out / f"cycle-0.3-1.0-{load}"
if not (f / "done.json").exists():
    dc.cycles(0.3, 1.0, load)
rec = dh.series(f)
assert len(rec) == 8
pd.DataFrame(rec).to_csv(dh.docs / (load + ".csv"), index=False)
shutil.copyfile(f / "main.sta", dh.docs / (load + ".sta"))
print(pd.DataFrame(rec)[["step", "center_z", "peak_goodman", "pressure_MPa"]])
