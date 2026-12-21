from .opt import table, design
from .cad import export, baseline
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import sys


def select():
    t = pd.read_csv(".femcache/pairs.csv")
    jobs = {}
    for k in ["score", "rotation", "fatigue", "mass", "cost", "count", "margin"]:
        r = t.sort_values([k, "score"]).iloc[0]
        jobs[k] = dict(Upper=design[int(r.u)], Lower=design[int(r.l)])
    for n in range(2, 7):
        r = (
            t[(table.Un.values[t.u] == n) & (table.Un.values[t.l] == n)]
            .nsmallest(1, "score")
            .iloc[0]
        )
        jobs["n" + str(n)] = dict(Upper=design[int(r.u)], Lower=design[int(r.l)])
    jobs["n2"] = jobs.pop("count")
    # compare changing exactly one design family from D427E
    jobs["position"] = baseline()
    jobs["profile"] = baseline()
    for label in ["Upper", "Lower"]:
        jobs["position"][label] = dict(
            jobs["position"][label], xy=[[22, 12], [22, -12], [61, 0]]
        )
        jobs["profile"][label] = dict(
            jobs["profile"][label], profile=[110, 32, 24.4, 23.6, 13.8]
        )
    return jobs


def make(arg):
    name, s = arg
    export("trials/" + name, s)
    print("done", name, flush=True)


if __name__ == "__main__":
    jobs = select()
    with ProcessPoolExecutor(3) as ex:
        list(ex.map(make, [(i, jobs[i]) for i in sys.argv[1:] or jobs]))
