"""Follow-up DOE. Force three seats into the dominant load-transfer region."""

from .search import np, out, pd, Path, yaml, bs, t, evaluate, cfg, copy
from .select import make
from concurrent.futures import ProcessPoolExecutor


def generate(n):
    rng = np.random.default_rng(562 + n)
    z = []
    for i in range(3600):
        s = copy.deepcopy(cfg["design"]["Upper"])
        a = rng.uniform(20, 26)
        b = a + rng.uniform(4, 11) * rng.choice([-1, 1])
        if b < 19.5:
            continue
        q = [[a, -20], [b, 0], [a + rng.uniform(-2, 2), 20]]
        last = rng.uniform(max(a, b) + 22, 74)
        if n == 4:
            q += [[last, rng.uniform(-5, 5)]]
        if n >= 5:
            q += [[last, -12], [last + rng.uniform(-4, 4), 12]]
        if n == 6:
            q += [[last + 21, 0]]
        L = int(rng.integers(76, 107))
        s["profile"] = [L, 31, 0, 0, 0]
        s["xy"] = sorted((np.round(np.array(q) * 2) / 2).tolist())
        y = np.interp(
            np.arange(16),
            [0, 4, 9, 13, 15],
            [31, 31, rng.uniform(15, 30), rng.uniform(13, 26), rng.uniform(7, 11)],
        )
        y[5:] += rng.normal(0, 1.2, 11)
        s["boundary"] = np.clip(y, 6, 31).round(2).tolist()
        v = evaluate(s, True)
        if v is None:
            continue
        # penalize weak net sections across the rows, prefer low mass
        score = (
            v[0] / 140
            + 0.65 * v[1] / 60
            + 0.35 * v[6] / 0.35
            + 0.6 * v[10]
            + 0.5 * v[3] / 0.25
        )
        z.append((score, s))
    if not z:
        raise ValueError(n)
    name = "D429" + "PQRS"[n - 3]
    lo = "D429C" if n in (3, 5) else "D429A"
    design = yaml.safe_load(Path("trials", lo, "conditions.yaml").read_text())["design"]
    design["Upper"] = min(z, key=lambda x: x[0])[1]
    print(name, len(z), design["Upper"]["xy"], flush=True)
    make((name, design))


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(generate, range(3, 7)))
