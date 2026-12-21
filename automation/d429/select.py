from .search import out, np, Path, json, pd
from automation.d428 import cad
import gzip
from concurrent.futures import ProcessPoolExecutor


def select():
    bank = {}
    for side in ["Upper", "Lower"]:
        data = []
        for label in (side, side + "Lean"):
            data.extend(json.load(gzip.open(out / (label + ".json.gz"))))
        bank[side] = data
    jobs = {}
    for name, nu, nl, weights in [
        ("D429A", 0, 0, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429B", 0, 0, [0.5, 0.22, 0.14, 0.11, 0.03]),
        ("D429C", 0, 0, [0.16, 0.14, 0.18, 0.36, 0.16]),
        ("D429D", 0, 0, [0.20, 0.28, 0.36, 0.12, 0.04]),
        ("D429E", 2, 2, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429F", 3, 3, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429G", 4, 3, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429H", 5, 3, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429I", 6, 4, [0.32, 0.19, 0.18, 0.2, 0.11]),
        ("D429J", 4, 2, [0.31, 0.12, 0.13, 0.39, 0.05]),
        ("D429K", 3, 2, [0.45, 0.20, 0.20, 0.12, 0.03]),
        ("D429L", 5, 2, [0.38, 0.21, 0.22, 0.14, 0.05]),
    ]:
        spec = {}
        for side, n in zip(bank, [nu, nl]):
            rows = [v for v in bank[side] if not n or len(v["design"]["xy"]) == n]
            spec[side] = min(rows, key=lambda v: np.dot(v["objectives"], weights))[
                "design"
            ]
        if spec not in jobs.values():
            jobs[name] = spec
    return jobs


def make(pair):
    name, s = pair
    import os

    os.chdir(".femcache/engine")
    from automation.d428.run import inspect_step

    os.chdir("../..")
    d = Path("trials") / name
    cad.export(d, s)
    parts, holes = inspect_step(d / "model.step", s)
    assert len(parts) == 12 and len(holes) == 8
    print(
        name,
        sum(v["volume"] for k, v in parts.items() if k.startswith(("Upper", "Lower")))
        * 7.85e-6,
        flush=True,
    )


if __name__ == "__main__":
    jobs = select()
    for name, s in jobs.items():
        print(name, *[(v["profile"][0], len(v["xy"])) for v in s.values()], flush=True)
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(make, jobs.items()))
