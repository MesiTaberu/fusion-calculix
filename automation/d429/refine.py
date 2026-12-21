"""Smooth free edge updates from C3D10 strain energy with layout mutation."""

from automation.d428.local import isolate
from automation.d428.cad import export
from .search import evaluate, poles, outline, out, cfg, response
import pandas as pd, numpy as np, yaml, copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor


def refine(id):
    d = Path("trials") / id
    design = yaml.safe_load((d / "conditions.yaml").read_text())["design"]
    base = response(cfg["design"]["Upper"])
    rng = np.random.default_rng(430 + ord(id[-1]))
    rows = []
    for step in range(6):
        name = id + "_" + str(step)
        r = isolate(name, 300, 3.3, folder=d, field=True)[0]
        s = design["Upper"]
        r["holes"] = len(s["xy"])
        r["stage"] = step
        y = evaluate(s, True)[:8] / base[:8]
        r["score"] = (
            0.19 * r["grams"] / 355.7
            + 0.12 * r["uz"] / 0.265
            + 0.10 * r["p99"] / 62
            + np.dot(y, [0.16, 0.15, 0.04, 0.06, 0.07, 0.03, 0, 0.08])
        )
        rows.append(r)
        pd.DataFrame(rows).to_csv(out / (id + "-local.csv"), index=False)
        if step == 5:
            break
        a = np.load(Path(".femcache/part") / name / "3.3/boundary.npz")
        q = a["xy"]
        p = np.c_[*poles(s)][2:-1]
        w = np.exp(-0.5 * (((p[:, None, :] - abs(q)) / 5) ** 2).sum(2)) * a["vol"]
        density = (w @ a["W"]) / np.maximum(w.sum(1), 1e-12)
        delta = np.clip(
            np.log((density + 1e-9) / (np.median(density) + 1e-9)) * 0.8 - 1.2,
            -2.8,
            1.7,
        )
        L = np.diff(np.eye(len(delta)), axis=0)
        delta = np.linalg.solve(np.eye(len(delta)) + 1.5 * L.T @ L, delta)
        options = []
        for j in range(450):
            m = copy.deepcopy(s)
            b = np.array(m["boundary"])
            yy = np.clip(
                b + rng.uniform(0.3, 1.6) * delta + rng.normal(0, 0.35, len(b)), 7, 31
            )
            yy[-1] = min(yy[-1], 12)
            m["boundary"] = yy.round(2).tolist()
            xy = list(m["xy"])
            if j % 6 == 1 and len(xy) > 2:
                xy.pop(rng.integers(len(xy)))
            if j % 6 == 2 and len(xy) < 6:
                xy.append([rng.uniform(20, 80), rng.uniform(-18, 18)])
            if j % 4:
                xy = sorted(
                    (
                        np.round((np.array(xy) + rng.normal(0, 1, (len(xy), 2))) * 2)
                        / 2
                    ).tolist()
                )
            m["xy"] = xy
            v = evaluate(m, True)
            if v is None:
                continue
            score = (v[:8] / base[:8]) @ np.array(
                [0.2, 0.22, 0.06, 0.08, 0.1, 0.08, 0.20, 0.06]
            )
            options.append((score, m))
        if not options:
            break
        design["Upper"] = min(options, key=lambda x: x[0])[1]
        d = Path(".femcache/refine") / name
        export(d, design)
    best = min(rows, key=lambda x: x["score"])
    print("best", id, best, flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        list(ex.map(refine, ["D429A", "D429G", "D429B"]))
