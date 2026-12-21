from .results import folders, metrics, fast
from pathlib import Path
import pandas as pd
import shutil

for name, d in folders().items():
    if not (d / "comparison.csv").exists():
        continue
    print(name, flush=True)
    sub = Path("compact") / name
    sub.mkdir(exist_ok=True, parents=True)
    shutil.copy(d / "comparison.csv", sub)
    if (d / "manifest.json").exists():
        shutil.copy(d / "manifest.json", sub)
    for f in d.glob("*/*/history.csv"):
        shutil.copy(f, sub / (f.parent.parent.name + f.parent.name + "-history.csv"))
    if (d / "contact").exists():
        shutil.copytree(d / "contact", sub / "contact", dirs_exist_ok=True)
    if name.startswith("spectrum-") and len(pd.read_csv(d / "comparison.csv")) == 7:
        pd.DataFrame([metrics(name[9:], d, True)]).to_csv(
            sub / "spectrum.csv", index=False
        )
    if "-" not in name and len(pd.read_csv(d / "comparison.csv")) == 6:
        pd.DataFrame(metrics(name, d)).to_csv(sub / "metrics.csv", index=False)
        for f in ["1", "0.3"]:
            for k in ["front1000", "LC11", "base"]:
                fast(d / f / k).to_csv(sub / (f + k + ".csv"), index=False)
        from .fields import draw

        draw(name, d, sub)
