from .search import out, np, pd, json, Path, yaml
from hashlib import sha256

raw = Path(".femcache/data429")
history = Path("docs/results/d428")
weights = dict(
    T=19, V=19, steel=13, umax=12, rotation=8, pressure=7, share=7, kg=8, bolts=7
)


def summarize():
    old = pd.read_csv(history / "runs.csv")
    baseline = old[
        old.model.isin(
            ["reference", "trim"]
            + [h + "-" + s for h in "BCDE" for s in ["reference", "trim"]]
        )
    ].copy()
    baseline["id"] = baseline.model.str.split("-").str[-1]
    baseline["level"] = baseline.tag.str[0]
    mass = pd.read_csv(history / "performance.csv").groupby("id").kg.first().to_dict()
    rows = [baseline]
    load = []
    contacts = []
    metrics = []
    for p in sorted(raw.glob("*/comparison.csv")):
        d = p.parent
        key = d.name.rsplit("-", 2)[0]
        name = key.split("-")[-1]
        if name.startswith("D430"):
            continue
        meta = json.loads((d / "manifest.json").read_text())
        assert meta["model"] == name
        for file, col in [("model.step", "step"), ("conditions.yaml", "conditions")]:
            b = (Path("trials") / name / file).read_bytes()
            assert sha256(b.replace(b"\r\n", b"\n")).hexdigest() == meta[col]
        f = pd.read_csv(p)
        if key.startswith(("native-", "relaxed-")):
            ct = d / "contact/front1000.csv"
            if ct.exists():
                z = pd.read_csv(ct)
                assert z.step.tolist() == list(range(1, 9))
                contacts.append(
                    z.assign(id=name, nominal=30 if key.startswith("relaxed") else 100)
                )
            continue
        if len(f) not in [6 if key == name else 3]:
            continue
        assert (
            f.residual_N.max() < 0.05
            and f.moment_Nmm.max() < 1
            and f.floor.max() < 1e-7
            and f.minJ.min() > 0
        )
        z = f[f.load == "base"].set_index("retained").avg_N
        assert abs(z[0.3] - 0.3 * z[1]) < 0.003
        spec = yaml.safe_load((Path("trials") / name / "conditions.yaml").read_text())[
            "design"
        ]
        parts_path = (
            out / "revB-parts.json"
            if name == "revB"
            else Path("trials") / name / "parts.json"
        )
        parts = json.loads(parts_path.read_text())
        mass[name] = (
            sum(
                v["volume"]
                for k, v in parts.items()
                if k.startswith(("Upper", "Lower"))
            )
            * 7.85e-6
        )
        if (d / "metrics.csv").exists():
            metrics.append(pd.read_csv(d / "metrics.csv"))
        rows.append(f.assign(id=name, level=f.tag.str[0], model=key, sha=meta["sha"]))
        for v in f.itertuples():
            a = pd.read_csv(
                d / ("1" if v.retained == 1 else "0.3") / v.load / "fasteners.csv"
            )
            assert a.offset.abs().max() < 1e-6 and len(a) == 8 * sum(
                len(s["xy"]) for s in spec.values()
            )
            for lab, t in a.groupby("label"):
                s = spec[lab[:5]]
                y = np.array(s["xy"])[:, 1] + s["front"]
                assert np.allclose(
                    t.sort_values("row").y, y - 450 if "Front" in lab else -y
                )
            load.append(
                a.assign(id=name, level=v.tag[0], load=v.load, retained=v.retained)
            )
    if metrics:
        pd.concat(metrics).to_csv(out / "ip.csv", index=False)
    if contacts:
        pd.concat(contacts).to_csv(out / "contact.csv", index=False)
    df = pd.concat(rows, ignore_index=True)
    if load:
        pd.concat(load).to_csv(out / "forces.csv", index=False)
    groups = []
    for b in load:
        if b.load.iloc[0] == "base":
            continue
        a = b[b.label.isin(["UpperLFront_SideL", "UpperRFront_SideR"])]
        for lab, t in a.groupby("label"):
            v = t.axial.clip(lower=0)
            groups.append(
                dict(
                    id=t.id.iloc[0],
                    level=t.level.iloc[0],
                    retained=t.retained.iloc[0],
                    load=t.load.iloc[0],
                    share=v.max() / v.sum(),
                    pair=v.nlargest(2).sum() / v.sum(),
                )
            )
    if not groups:
        return
    oldload = pd.read_csv(out / "control-forces.csv")
    groups += oldload.to_dict("records")
    by = ["id", "level", "retained", "load"]
    df = df.merge(
        pd.DataFrame(groups).groupby(by).max().reset_index(), on=by, how="left"
    )
    df["kg"] = df.id.map(mass)
    for name in df.id.unique():
        s = yaml.safe_load((Path("trials") / name / "conditions.yaml").read_text())[
            "design"
        ]
        df.loc[df.id == name, ["upper", "lower", "bolts"]] = [
            len(s["Upper"]["xy"]),
            len(s["Lower"]["xy"]),
            8 * sum(len(x["xy"]) for x in s.values()),
        ]
    df.to_csv(out / "results.csv", index=False)
    z = (
        df.query("level=='A' and load!='base'")
        .set_index(["retained", "load"])
        .sort_index()
    )
    ref = z[z.id == "trim"][list(weights)]
    scores = []
    for name, h in z.groupby("id"):
        if len(h) != 4:
            continue
        gain = h[list(weights)] / ref
        coeff = pd.Series(weights) / 100
        assert gain.notna().all().all()
        q = gain @ coeff
        scores.append(
            dict(
                id=name,
                score=0.3 * q.loc[1].mean() + 0.7 * q.loc[0.3].mean(),
                initial=q.loc[1].mean(),
                retained=q.loc[0.3].mean(),
                **(0.3 * gain.loc[1].mean() + 0.7 * gain.loc[0.3].mean()).to_dict(),
            )
        )
    rank = pd.DataFrame(scores).sort_values("score")
    radii = pd.read_csv(out / "inspection.csv").groupby("id").min_radius.min()
    rank["radius_ok"] = rank.id.map(radii).ge(5) | ~rank.id.str.startswith("D429")
    rank.to_csv(out / "ranking.csv", index=False)
    print(rank[["id", "score", "initial", "retained"]].round(4).to_string(index=False))
    print(
        z.loc[(0.3, "front1000")][["id", "kg", "T", "V", "steel", "umax", "share"]]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    summarize()
