from pathlib import Path
import json
import pandas as pd
from .results import rank, out

root = Path(".femcache/full")


def collect():
    raw = []
    metrics = []
    cycles = []
    spec = []
    for d in sorted(root.iterdir()):
        if not (d / "comparison.csv").exists():
            continue
        raw.append(pd.read_csv(d / "comparison.csv").assign(model=d.name))
        if (d / "metrics.csv").exists():
            metrics.append(pd.read_csv(d / "metrics.csv"))
        if (d / "spectrum.csv").exists():
            spec.append(pd.read_csv(d / "spectrum.csv"))
        if (d / "contact/front1000.csv").exists():
            cycles.append(pd.read_csv(d / "contact/front1000.csv").assign(id=d.name))
    runs = pd.concat(raw, ignore_index=True)
    runs.to_csv(out / "runs.csv", index=False)
    if spec:
        pd.concat(spec).to_csv(out / "spectrum.csv", index=False)
    hist = []
    schema = []
    for d in sorted(root.iterdir()):
        if (d / "manifest.json").exists():
            item = json.loads((d / "manifest.json").read_text())
            schema.append(
                dict(
                    id=d.name,
                    **{
                        k: item[k]
                        for k in ["sha", "engine", "step", "conditions", "solver"]
                    },
                )
            )
        for path in sorted(d.glob("*-history.csv")):
            hist.append(pd.read_csv(path).assign(id=d.name, case=path.stem[:-8]))
    if hist:
        pd.concat(hist).to_csv(out / "iterations.csv", index=False)
    if schema:
        pd.DataFrame(schema).to_csv(out / "sources.csv", index=False)
    if cycles:
        pd.concat(cycles).to_csv(out / "cycles.csv", index=False)
    df = pd.concat(metrics, ignore_index=True)
    df.to_csv(out / "performance.csv", index=False)
    q = rank(df)
    creep = runs[runs.model.str.startswith("creep-")].copy()
    creep.index = creep.model.str[6:]
    q["creep_mm"] = abs(creep.center)
    assert q.creep_mm.notna().all()
    q["overall"] = 0.96 * q.overall + 0.04 * q.creep_mm / q.loc["reference", "creep_mm"]
    q = q.sort_values("overall")
    q.to_csv(out / "ranking.csv")
    f = df.query("retained==.3 and load=='front1000'").set_index("id")
    f = f.loc[q.index]
    f.loc[["minus", "reference", "plus", "position", "profile"]].to_csv(
        out / "ablation.csv"
    )
    f.loc[["n" + str(i) for i in range(2, 7)]].to_csv(out / "counts.csv")
    keys = "kg cost count T V cv wood pressure umax rotation steel good bolt slip opening Dsteel Dbolt".split()
    (100 * (1 - f[keys] / f.loc["reference", keys])).to_csv(out / "improvement.csv")
    print(
        q[
            ["overall", "stiff", "durable", "kg", "cost", "count", "robust", "creep_mm"]
        ].round(4)
    )
    print(f[["nu", "nl", "T", "V", "steel", "umax"]].round(3))


if __name__ == "__main__":
    collect()
