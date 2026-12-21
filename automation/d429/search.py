"""Free edge control displacements and discrete joint layouts, SI-derived N mm."""

from pathlib import Path
import yaml, numpy as np, pandas as pd, json, copy
from scipy.interpolate import BSpline
from automation.d428.doe import response, margin

out = Path("docs/results/d429")
out.mkdir(exist_ok=True, parents=True)
cfg = yaml.safe_load(Path("trials/revB/conditions.yaml").read_text())
N = 19
t = np.r_[np.zeros(3), np.linspace(0, 1, N - 2), np.ones(3)]
bs = BSpline(t, np.eye(N), 3)
P, P1, P2 = [bs(np.linspace(0, 1, 121), i) for i in range(3)]


def poles(s):
    L, R = s["profile"][:2]
    return np.r_[np.linspace(8, L - 7, N - 2), L, L], np.r_[R, R, s["boundary"], 0]


def outline(s):
    x, y = poles(s)
    return P @ x, P @ y


def evaluate(s, up):
    x, y = poles(s)
    dx, dy = P1 @ x, P1 @ y
    curvature = np.abs(dx * (P2 @ y) - dy * (P2 @ x)) / (dx**2 + dy**2) ** 1.5
    if curvature.max() > 1 / 5 or margin(s) < 0.35:
        return None
    try:
        v = response(s, up)
    except (ValueError, np.linalg.LinAlgError):
        return None
    if not np.isfinite(v).all():
        return None
    xx, yy = outline(s)
    q = np.asarray(s["xy"])
    net = 2 * yy - 2 * np.sqrt(np.maximum(0, 36 - (xx[:, None] - q[:, 0]) ** 2)).sum(1)
    stress = np.max((1 - xx / x[-1]).clip(0) ** 1.5 / np.maximum(net, 1)) * 2 * y[0]
    return np.r_[v, stress, curvature.max(), margin(s)]


def search(up, lean=False):
    rng = np.random.default_rng(429 + up + lean * 10)
    label = "Upper" if up else "Lower"
    base = cfg["design"][label]
    R = base["profile"][1]
    L = base["profile"][0]
    scale = response(base, up)
    pool = []
    hist = []
    seen = set()

    def seed(n):
        s = copy.deepcopy(base)
        l = int(rng.integers(max(68, 15 * n - 3), L + 1)) if n < 6 or up else L
        s["profile"] = [l, R, 0, 0, 0]
        s["boundary"] = np.r_[np.full(12, R), R * 0.91, R * 0.76, R * 0.57, 9].tolist()
        if lean:
            s["boundary"] = (
                np.clip(np.linspace(R, 10, 16) + rng.normal(0, 1, 16), 9, R)
                .round(2)
                .tolist()
            )
        first = rng.uniform(20, 27)
        last = (
            rng.uniform(max(first + 22, l - 32), l - 15) if l > first + 37 else l - 15
        )
        xy = []
        for i in range(n):
            a = first + (last - first) * (i // 2) / max(1, (n - 1) // 2)
            d = (1 - 2 * (i % 2)) * rng.uniform(11, 17)
            if n % 2 and i == n - 1:
                d = rng.uniform(-4, 4)
            if n == 2 and rng.random() < 0.6 and i == 1:
                a = last
            xy.append([a + rng.uniform(-2, 2), d])
        s["xy"] = xy
        return s

    def vary(a):
        s = copy.deepcopy(a)
        q = list(s["xy"])
        n = len(q)
        if rng.random() < 0.19:
            if n > 2 and (n == 6 or rng.random() < 0.56):
                q.pop(rng.integers(n))
            elif n < 6:
                q.append([rng.uniform(20, s["profile"][0] - 12), rng.uniform(-17, 17)])
        if rng.random() < 0.3:
            s["profile"][0] = int(np.clip(s["profile"][0] + rng.integers(-5, 6), 64, L))
        q = np.array(q, float)
        q += rng.normal(0, rng.uniform(0.4, 3), q.shape) * (
            rng.random((len(q), 1)) < 0.58
        )
        s["xy"] = q.tolist()
        y = np.array(s["boundary"])
        j = rng.integers(len(y))
        y += rng.normal(-0.65, 2.1) * np.exp(
            -0.5 * ((np.arange(len(y)) - j) / rng.uniform(0.8, 3.5)) ** 2
        )
        y = np.clip(y, 9, R)
        y[-1] = np.clip(y[-1], 5, 12)
        s["boundary"] = y.round(2).tolist()
        return s

    def add(s, g):
        s["xy"] = sorted((np.round(np.array(s["xy"]) * 2) / 2).tolist())
        key = str(s)
        if key in seen:
            return
        seen.add(key)
        v = evaluate(s, up)
        if v is None:
            return
        a = v[:8] / scale[:8]
        f = np.r_[
            0.42 * a[0] + 0.38 * a[1] + 0.2 * a[2],
            0.5 * a[3] + 0.5 * a[4],
            0.55 * a[5] + 0.45 * v[10],
            a[6],
            a[7],
        ]
        pool.append((s, v, f, g))

    weights = np.array(
        [
            [0.32, 0.19, 0.18, 0.2, 0.11],
            [0.5, 0.22, 0.14, 0.11, 0.03],
            [0.16, 0.14, 0.18, 0.36, 0.16],
            [0.20, 0.28, 0.36, 0.12, 0.04],
        ]
    )
    if lean:
        weights = np.array(
            [
                [0.18, 0.10, 0.14, 0.48, 0.1],
                [0.32, 0.12, 0.08, 0.44, 0.04],
                [0.2, 0.12, 0.15, 0.5, 0.03],
                [0.1, 0.15, 0.16, 0.56, 0.03],
            ]
        )
        label += "Lean"
    elite = []
    for gen in range(51):
        for n in range(2, 7):
            for _ in range(115 if not gen else 4):
                add(seed(n), gen)
        if gen:
            for _ in range(200):
                add(vary(pool[rng.choice(elite)][0]), gen)
        F = np.array([z[2] for z in pool])
        scores = F @ weights.T
        elite = set()
        for n in range(2, 7):
            ids = np.flatnonzero([len(z[0]["xy"]) == n for z in pool])
            if not len(ids):
                continue
            for col in scores.T:
                elite.update(ids[np.argsort(col[ids])[:4]])
        elite = sorted(elite)
        hist.append([gen, len(seen), len(pool), *scores.min(axis=0)])
    pd.DataFrame(
        hist,
        columns=["gen", "trials", "accepted", "balance", "joint", "light", "stiff"],
    ).to_csv(out / (label + "-history.csv"), index=False)
    import gzip

    with gzip.open(out / (label + ".json.gz"), "wt") as f:
        json.dump(
            [
                dict(design=s, values=v.tolist(), objectives=a.tolist(), gen=g)
                for s, v, a, g in pool
            ],
            f,
        )
    print(label, hist[-1], flush=True)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(4) as ex:
        list(ex.map(search, [True, False] * 2, [False, False, True, True]))
