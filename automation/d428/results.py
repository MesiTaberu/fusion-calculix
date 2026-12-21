import json, sys, yaml, numpy as np, pandas as pd
from pathlib import Path
from .doe import out, response, margin

engine = Path(".femcache/engine").resolve()
sys.path.insert(0, str(engine))
from src.fatigue import metal
from src.durwood import axes, lrt, peaks, CFG


def design(id):
    return yaml.safe_load(Path("trials", id, "conditions.yaml").read_text())["design"]


def folders():
    return {
        d.parent.name.rsplit("-", 2)[0]: d.parent
        for d in sorted(Path(".femcache/artifacts").glob("*/retrieved"))
    }


def fast(path):
    return (
        pd.read_csv(path / "fasteners.csv")
        .sort_values(["label", "row"])
        .reset_index(drop=True)
    )


def metrics(id, d, spectrum=False):
    s = design(id)
    u, l = s.values()
    parts = json.loads((d / "parts.json").read_text())
    kg = (
        sum(v["volume"] for k, v in parts.items() if k.startswith(("Upper", "Lower")))
        * 7.85e-6
    )
    grain = json.loads((d / "resolved.json").read_text())["settings"]["geometry"][
        "grain"
    ]
    m = np.load(d / "split.npz")
    p = m["p"]
    daily = yaml.safe_load((engine / "config/durability.yaml").read_text())["daily"]
    count = sum(len(z["xy"]) * 8 for z in s.values())
    cost = (
        0.35 * kg / 3
        + 0.50 * sum(len(z["xy"]) * z["diameter"] / 36 for z in s.values())
        + 0.15 * (1 + 0.25 * sum(u[k] != l[k] for k in ("t", "diameter", "ri")))
    )
    rec = []
    ds = 0
    db = 0
    for f, g in pd.read_csv(d / "comparison.csv").groupby("retained"):
        base = d / str(float(f) if f < 1 else 1)
        low = np.load(base / "base/solution.npz")["ip"]
        a = fast(base / "base")
        D = np.where(a.label.str.startswith("Upper"), u["diameter"], l["diameter"])
        root = D - 0.9382 * np.where(D == 6, 1, 0.8)
        for row in g.to_dict("records"):
            tag = row["load"]
            if tag == "base":
                continue
            path = base / tag
            b = fast(path)
            assert a[["label", "row"]].equals(b[["label", "row"]]) and len(b) == count
            high = np.load(path / "solution.npz")["ip"]
            met = metal(low[p >= 4], high[p >= 4])
            delta = b[["tx", "ty", "tz"]] - a[["tx", "ty", "tz"]]
            stress = abs(b.axial - a.axial) * 4 / (
                np.pi * root**2
            ) + 32 * 6 * np.linalg.norm(delta, axis=1) / (np.pi * root**3)
            if spectrum:
                ds = ds + 3650 * daily[tag] / met["life"]
                db = db + 3650 * daily[tag] / 2e6 * (stress / 50) ** 3
            wood = []
            for j, name in enumerate(m["names"][:4]):
                Q = axes(grain[name])
                v = peaks(lrt(low[p == j], Q), lrt(high[p == j], Q))
                r = v / np.array(
                    [
                        x or np.inf
                        for x in CFG["Oak" if not j else "Rubber"]["strengths"]
                    ]
                )
                wood.append([r.max(), r[..., 1:3].max(), r[..., 4:6].max()])
            w, split, crush = np.max(wood, axis=0)
            rec.append(
                dict(
                    id=id,
                    nu=len(u["xy"]),
                    nl=len(l["xy"]),
                    count=count,
                    kg=kg,
                    cost=cost,
                    wood=w,
                    split=split,
                    crush=crush,
                    cv=b.axial.std(ddof=0) / b.axial.mean(),
                    good=met["goodman"].max(),
                    Dsteel=10000 / met["life"].min(),
                    bolt=stress.max(),
                    Dbolt=0.005 * (stress.max() / 50) ** 3,
                    slip=b.slip_mm.max(),
                    **row,
                )
            )
    if spectrum:
        return dict(id=id, Dsteel10=ds.max(), Dbolt10=db.max())
    assert len(rec) == 4
    return rec


def perturb(id):
    rng = np.random.default_rng(428)
    ratios = []
    miss = []
    for j, z in enumerate(design(id).values()):
        y = response(z, j == 0)[[0, 1, 3, 4, 5]]
        for _ in range(256):
            v = dict(
                z,
                xy=np.asarray(z["xy"]) + rng.uniform(-0.5, 0.5, (len(z["xy"]), 2)),
                t=z["t"] + rng.uniform(-0.1, 0.1),
                profile=np.asarray(z["profile"]) + rng.uniform(-0.25, 0.25, 5),
            )
            miss.append(margin(v) < 0)
            ratios.append(max(response(v, j == 0)[[0, 1, 3, 4, 5]] / y))
    return np.quantile(ratios, 0.95) - 1, np.mean(miss)


def rank(df):
    from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

    weights = dict(
        T=10,
        V=10,
        cv=5,
        wood=10,
        pressure=5,
        steel=5,
        good=7,
        bolt=8,
        umax=12,
        rotation=8,
        kg=6,
        count=5,
        cost=5,
    )
    rows = []
    for id, g in df.groupby("id"):
        h = g.set_index(["retained", "load"]).sort_index()
        b = df[df.id == "reference"].set_index(["retained", "load"]).sort_index()
        a = h[list(weights)] / b[list(weights)]
        x = 0.3 * a.loc[1].mean() + 0.7 * a.loc[0.3].mean()
        deg = np.maximum(
            0,
            h.loc[0.3, ["umax", "V", "rotation"]].values
            / h.loc[1, ["umax", "V", "rotation"]].values
            - 1,
        ).mean()
        r, m = perturb(id)
        rows.append(dict(id=id, **x, loss=deg, variation=r, miss=m))
    q = pd.DataFrame(rows).set_index("id")
    q["robust"] = 1 + q.variation + q.miss
    for k in ["loss", "robust"]:
        if k == "loss":
            q[k] += 1
        q[k] /= q.loc["reference", k]
    weights.update(loss=2, robust=2)
    q["overall"] = sum(q[k] * v / 100 for k, v in weights.items())
    q["stiff"] = 0.6 * q.umax + 0.4 * q.rotation
    q["durable"] = (q.wood + q.good + q.bolt + q.pressure) / 4
    q["pareto"] = False
    ix = NonDominatedSorting().do(
        q[["stiff", "durable", "T", "V", "cost", "kg", "count", "robust"]].values,
        only_non_dominated_front=True,
    )
    q.loc[q.index[ix], "pareto"] = True
    return q.sort_values("overall")


if __name__ == "__main__":
    dirs = folders()
    rows = []
    raw = []
    spec = []
    for name, d in dirs.items():
        if not (d / "comparison.csv").exists():
            continue
        raw.append(pd.read_csv(d / "comparison.csv").assign(model=name))
        if name.startswith("spectrum-"):
            spec.append(metrics(name[9:], d, True))
        if "-" not in name and len(raw[-1]) == 6:
            rows += metrics(name, d)
    pd.concat(raw).to_csv(out / "runs.csv", index=False)
    pd.DataFrame(spec).to_csv(out / "spectrum.csv", index=False)
    df = pd.DataFrame(rows)
    df.to_csv(out / "performance.csv", index=False)
    q = rank(df)
    q.to_csv(out / "ranking.csv")
    print(q[["overall", "stiff", "durable", "kg", "count", "robust"]].round(3))
