"""GP expected improvement on six mixed catalog coordinates; batch diversity."""

from .opt import (
    index,
    utility,
    objectives,
    design,
    out,
    rng,
    norm,
    Sobol,
    ExtraTreesRegressor,
)
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
import gzip

pts = Sobol(6, seed=487).random_base2(14)
ids = np.array(
    [
        [index(2 + int(v[i] * 5), 5 + int(v[i + 1] * 2), v[i + 2]) for i in [0, 3]]
        for v in pts
    ]
)
tr = list(range(72))
log = []
for iteration in range(20):
    y = utility(objectives(*ids[tr].T))
    GP = GaussianProcessRegressor(
        Matern(0.22, nu=1.5), alpha=0.015, optimizer=None, normalize_y=True
    ).fit(pts[tr], y)
    cand = rng.choice(len(pts), 4096, replace=False)
    mu, sd = GP.predict(pts[cand], return_std=True)
    z = (min(y) - mu) / (sd + 1e-9)
    ei = (min(y) - mu) * norm.cdf(z) + sd * norm.pdf(z)
    ei[np.isin(cand, tr)] = -1
    log.append([len(tr), y.min(), *ids[tr[np.argmin(y)]]])
    tr.extend(cand[np.argsort(ei)[-24:]])
pd.DataFrame(log, columns=["calls", "best", "u", "l"]).to_csv(
    out / "gp.csv", index=False
)
with gzip.GzipFile(str(out / "specs.json.gz"), "wb", mtime=0) as f:
    f.write(Path(".femcache/specs.json").read_bytes())


def features(s):
    return [
        len(s["xy"]),
        s["diameter"],
        s["t"],
        s["ri"],
        s["front"],
        s["rear"],
        *s["profile"],
        *np.pad(np.ravel(s["xy"]), (0, 12 - 2 * len(s["xy"]))),
    ]


X = np.array(list(map(features, design)))
names = "n D t Ri front rear length halfwidth b w tip".split() + [
    f"{i}{j}" for j in range(1, 7) for i in "xy"
]
rows = []
for k in ["upper", "lower"]:
    a = np.arange(len(X))
    b = a * 0
    y = utility(objectives(a, b) if k == "upper" else objectives(b, a))
    x, v, t, w = train_test_split(X, y, test_size=0.23, random_state=428)
    model = ExtraTreesRegressor(n_estimators=72, random_state=428).fit(x, t)
    imp = permutation_importance(model, v, w, n_repeats=6, random_state=428)
    frac = np.clip(imp.importances_mean, 0, None)
    rows.extend(
        [
            [k, n, r, s, model.score(v, w), i]
            for n, r, s, i in zip(
                names, imp.importances_mean, imp.importances_std, frac / frac.sum()
            )
        ]
    )
pd.DataFrame(
    rows, columns=["tier", "variable", "deltaR2", "std", "R2", "share"]
).to_csv(out / "sensitivity.csv", index=False)
print(log[-1])
