import pandas as pd, numpy as np, json
from pathlib import Path
from pymoo.core.variable import Integer, Choice, Real
from pymoo.core.problem import ElementwiseProblem
from pymoo.core.mixed import (
    MixedVariableMating,
    MixedVariableSampling,
    MixedVariableDuplicateElimination,
)
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.algorithms.moo.nsga3 import NSGA3
from pymoo.util.ref_dirs import get_reference_directions
from pymoo.optimize import minimize
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
from pymoo.indicators.hv import HV
from .doe import out, keys
from sklearn.ensemble import ExtraTreesRegressor
from scipy.stats import norm
from scipy.stats.qmc import Sobol

rng = np.random.default_rng(428)
design = json.loads(Path(".femcache/specs.json").read_text())
table = pd.read_csv(out / "library.csv")
N = len(table)
# interpolating code selects feasible catalog rows sorted on mass within each mixed group
groups = {}
for n in range(2, 7):
    for d in [5, 6]:
        groups[n, d] = np.array(
            sorted(
                [
                    i
                    for i, s in enumerate(design)
                    if len(s["xy"]) == n and s["diameter"] == d
                ],
                key=lambda i: table.Ukg[i],
            )
        )


def index(n, d, f):
    pool = groups[n, d]
    return pool[min(len(pool) - 1, int(f * len(pool)))]


meta = np.array(
    [[s["diameter"], s["front"], s["rear"], s["t"], s["ri"]] for s in design]
)


def objectives(a, b):
    u = U[a]
    l = L[b]
    raw = []
    for row, idx in [(u, a), (l, b)]:
        t, v, cv, p, rot, steel, m, n, margin, loss = row.T
        D, front, rear, h, r = meta[idx].T
        # estimated end moment penalty; assembly workload measured in relative units
        transfer = 1 + (front - 62) / 430 + abs(front - rear) / 850
        screw = (t + v * 1.2) * transfer * (6 / D) ** 2
        wood = p * transfer * 200 + t / (D * 13) * 30
        life = (steel / 50) ** 3 + (screw / 180) ** 3
        stiff = rot * transfer
        cost = 12 * m + n * (1 + 0.1 * (D - 5))
        raw.append(
            np.stack(
                [screw * (1 + 0.12 * cv), wood, life, stiff, loss, margin, m, cost, n],
                axis=-1,
            )
        )
    # shared load path gives upper seat more influence
    return (
        raw[0] * np.array([0.8, 0.8, 0.8, 0.8, 0.8, 0.5, 0.5, 0.5, 0.5])
        + raw[1] * np.array([0.2, 0.2, 0.2, 0.2, 0.2, 0.5, 0.5, 0.5, 0.5])
    ) / ref


U = table[["U" + k for k in keys]].values
L = table[["L" + k for k in keys]].values
ref = 1.0
ref = objectives(0, 0)


def aggregate(F):
    return np.stack(
        [
            F[..., 0] * 0.5 + F[..., 1] * 0.5,
            F[..., 2],
            F[..., 3] * 0.8 + F[..., 4] * 0.2,
            F[..., 5],
            F[..., 6] * 0.45 + F[..., 7] * 0.35 + F[..., 8] * 0.2,
        ],
        -1,
    )


def utility(F):
    return aggregate(F) @ np.array([0.27, 0.18, 0.22, 0.08, 0.25])


def pair(x):
    return tuple(index(x[k + "n"], x[k + "d"], x[k + "r"]) for k in "ul")


class P(ElementwiseProblem):
    def __init__(self):
        vs = {}
        for k in "ul":
            vs[k + "n"] = Integer(bounds=(2, 6))
            vs[k + "d"] = Choice(options=[5, 6])
            vs[k + "r"] = Real(bounds=(0, 1))
        super().__init__(vars=vs, n_obj=5)

    def _evaluate(self, x, out, *args, **kwargs):
        out["F"] = aggregate(objectives(*pair(x)))


def search():
    hist = []
    pool = set()
    for alg in ["NSGA2", "NSGA3"]:
        opts = dict(
            pop_size=72,
            sampling=MixedVariableSampling(),
            mating=MixedVariableMating(
                eliminate_duplicates=MixedVariableDuplicateElimination()
            ),
            eliminate_duplicates=MixedVariableDuplicateElimination(),
        )
        algo = (
            NSGA2(**opts)
            if alg == "NSGA2"
            else NSGA3(
                ref_dirs=get_reference_directions("das-dennis", 5, n_partitions=4),
                **opts,
            )
        )

        def cb(obj):
            ids = np.array([pair(x) for x in obj.pop.get("X")])
            pool.update(map(tuple, ids))
            F = objectives(*ids.T)
            hist.append(
                [
                    alg,
                    obj.evaluator.n_eval,
                    min(utility(F)),
                    HV(ref_point=np.full(5, 1.8))(aggregate(F)),
                ]
            )

        minimize(P(), algo, ("n_gen", 50), seed=428, callback=cb)
    # discrete Bayesian acquisition via empirical tree ensemble predictive distribution
    x = Sobol(6, seed=428).random_base2(15)
    ids = np.array(
        [
            [index(2 + int(v[i] * 5), 5 + int(v[i + 1] * 2), v[i + 2]) for i in [0, 3]]
            for v in x
        ]
    )
    train = list(range(144))
    for step in range(25):
        F = objectives(*ids[train].T)
        y = utility(F)
        et = ExtraTreesRegressor(
            n_estimators=48, min_samples_leaf=2, random_state=step
        ).fit(x[train], y)
        sub = rng.choice(len(x), 4096, replace=False)
        pred = np.array([e.predict(x[sub]) for e in et.estimators_])
        mu = pred.mean(0)
        sd = pred.std(0) + 1e-8
        z = (y.min() - mu) / sd
        ei = (y.min() - mu) * norm.cdf(z) + sd * norm.pdf(z)
        ei[np.isin(sub, train)] = -1
        pool.update(map(tuple, ids[train]))
        hist.append(
            [
                "ET-EI",
                len(train),
                min(y),
                HV(ref_point=np.full(5, 1.8))(
                    aggregate(F)[
                        NonDominatedSorting().do(
                            aggregate(F), only_non_dominated_front=True
                        )
                    ]
                ),
            ]
        )
        train.extend(sub[np.argsort(ei)[-144:]])
    pd.DataFrame(hist, columns=["method", "calls", "best", "hv"]).to_csv(
        out / "methods.csv", index=False
    )
    # add broad space-filling combinations, and independent per-hole optima
    pool.update(map(tuple, ids))
    for n in range(2, 7):
        ix = np.where(table.Un.values == n)[0]
        a = ix[utility(objectives(ix, np.zeros(len(ix), int))).argmin()]
        b = ix[utility(objectives(np.zeros(len(ix), int), ix)).argmin()]
        pool.add((a, b))
    pool.add((0, 0))
    ids = np.array(sorted(pool))
    F = objectives(*ids.T)
    tf = pd.DataFrame(
        F, columns="bolt wood fatigue rotation loss margin mass cost count".split()
    )
    tf["u"], tf["l"] = ids.T
    tf["score"] = utility(F)
    opt = NonDominatedSorting().do(aggregate(F), only_non_dominated_front=True)
    tf.loc[opt].sort_values("score").to_csv(out / "pareto.csv", index=False)
    tf.to_csv(".femcache/pairs.csv", index=False)
    for k in ["score", "rotation", "fatigue", "mass", "cost", "count", "margin"]:
        t = tf.sort_values([k, "score"]).iloc[0]
        print(k, t.u, t.l, t.score)
    print("size", len(ids), len(opt))


if __name__ == "__main__":
    search()
