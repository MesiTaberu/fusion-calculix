"""Geometry, force balance and rank reproducibility checks."""

from .aggregate import root
import hashlib, json
from pathlib import Path
from .doe import edges, margin, out
from .results import design
import numpy as np, pandas as pd
from scipy.spatial.distance import pdist


def check():
    df = pd.read_csv(out / "performance.csv")
    runs = pd.read_csv(out / "runs.csv")
    assert (
        (runs.minJ > 0).all()
        and (runs.residual_N < 0.05).all()
        and (runs.moment_Nmm < 1).all()
    )
    assert (runs.floor < 1e-7).all() and (runs.frd < 1e-4).all()
    assert (runs.contact_error < 1e-6).all() and (runs.curve_error < 0.01).all()
    for key in runs.model.unique():
        folder = root / key
        m = json.loads((folder / "manifest.json").read_text())
        design_dir = Path("trials") / m["model"]
        assert m["model"] == key.split("-", 1)[-1]
        for file, tag in [("conditions.yaml", "conditions"), ("model.step", "step")]:
            raw = (design_dir / file).read_bytes()
            assert m[tag] in [
                hashlib.sha256(data).hexdigest()
                for data in (raw, raw.replace(b"\r\n", b"\n"))
            ], (key, tag)
        if key.startswith(("native-", "relaxed-")):
            cycle = pd.read_csv(folder / "contact/front1000.csv")
            assert cycle.step.tolist() == list(range(1, 9))
            assert np.isfinite(
                cycle.loc[cycle.step.isin([3, 5, 7]), "peak_goodman"]
            ).all()
    rows = []
    for name in df.id.unique():
        d = design(name)
        g = runs[runs.model == name]
        assert len(g) == 6 and len(g[["retained", "load"]].drop_duplicates()) == 6
        pre = g[g.load == "base"].set_index("retained").avg_N
        assert abs(pre[0.3] - 0.3 * pre[1]) < 0.003
        for k, s in d.items():
            q = np.array(s["xy"])
            D = s["diameter"]
            x, y = edges(s)
            k0 = s["ri"] / np.tan(np.deg2rad(40 if k == "Upper" else 50))
            net = 2 * y - 2 * np.sqrt(
                np.maximum(0, D**2 - (x[:, None] - q[:, 0]) ** 2)
            ).sum(1)
            valid = (x >= q[:, 0].min() - D) & (x <= q[:, 0].max() + D)
            assert margin(s) >= 0
            assert 2 <= len(q) <= 6 and D in [5, 6]
            rows.append(
                dict(
                    id=name,
                    tier=k,
                    n=len(q),
                    D=D,
                    t=s["t"],
                    Ri=s["ri"],
                    L=s["profile"][0],
                    width=s["profile"][1] * 2,
                    min_pitch=pdist(q).min(),
                    min_from_corner=min(q[:, 0]),
                    end=min(s["front"] + min(q[:, 1]), s["rear"] - max(q[:, 1])),
                    web_mm=net[valid].min(),
                    net_mm2=net[valid].min() * s["t"],
                    csk_to_bend=min(q[:, 0]) - k0 - D,
                    edge_ligament=np.hypot(
                        x[:, None] - q[:, 0], y[:, None] - abs(q[:, 1])
                    ).min()
                    - D,
                    back=30 - s["t"] - 14,
                    engagement_max=16 - s["t"],
                    drill_clearance=min(q[:, 0]) * np.sin(np.deg2rad(80)) - 8,
                )
            )
        for f in ("1", "0.3"):
            for load in ["base", "front1000", "LC11"]:
                b = pd.read_csv(root / name / (f + load + ".csv"))
                assert len(b) == sum(len(v["xy"]) * 8 for v in d.values())
                assert b.offset.abs().max() < 1e-6
                assert b.groupby(["label", "row"]).size().max() == 1
                for label, sub in b.groupby("label"):
                    s = d[label[:5]]
                    assert len(sub) == len(s["xy"])
                    assert (
                        np.max(
                            abs(
                                sub.y
                                - (
                                    np.array(s["xy"])[:, 1]
                                    + (
                                        -450 + s["front"]
                                        if "Front" in label
                                        else -s["rear"]
                                    )
                                )
                            )
                        )
                        < 1e-5
                    )
    pd.DataFrame(rows).to_csv(out / "geometry.csv", index=False)
    print(len(rows), "tier geometries,", len(runs), "equilibria")


if __name__ == "__main__":
    check()
