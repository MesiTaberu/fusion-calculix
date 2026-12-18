"""Independent affine P2 assembly and CCX solver comparison on identical beam decks."""

from pathlib import Path
import time, numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from src.beam import beam
from src.solve import run
from src.jobs import cwd
from src.post import dat


def independent(text):
    def parse(keyword):
        return [
            s.split(",")
            for s in text.split(keyword + "\n")[1].split("*")[0].strip().splitlines()
        ]

    x = np.array(parse("*NODE,NSET=N"), float)[:, 1:]
    e = np.array(parse("*ELEMENT,TYPE=C3D10,ELSET=B"), int)[:, 1:] - 1
    a = x[e[:, :4]]
    j = a[:, 1:] - a[:, :1]
    g = np.linalg.inv(j).transpose(0, 2, 1)
    g = np.concatenate((-g.sum(1, keepdims=True), g), axis=1)
    n = len(x) * 3
    K = np.zeros((len(e), 30, 30))
    E, nu = 12150, 0.3
    mu = E / (2 * (1 + nu))
    lam = 2 * mu * nu / (1 - 2 * nu)
    for L in np.eye(4) / np.sqrt(5) + (1 - 1 / np.sqrt(5)) / 4:
        d = np.stack(
            [g[:, i] * (4 * L[i] - 1) for i in range(4)]
            + [
                4 * (L[i] * g[:, k] + L[k] * g[:, i])
                for i, k in [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
            ],
            axis=1,
        )
        for i in range(3):
            for k in range(3):
                K[:, i::3, k::3] += (
                    lam * d[:, :, i, None] * d[:, None, :, k]
                    + mu * d[:, :, k, None] * d[:, None, :, i]
                    + (mu * d @ d.transpose(0, 2, 1) if i == k else 0)
                )
    K *= np.linalg.det(j)[:, None, None] / 24
    ix = (e[:, :, None] * 3 + np.arange(3)).reshape(len(e), 30)
    A = coo_matrix(
        (K.ravel(), (ix.repeat(30, 1).ravel(), np.tile(ix, (1, 30)).ravel())),
        shape=(n, n),
    ).tocsr()
    free = np.ones(n, bool)
    f = np.zeros(n)
    for i, k, l in np.array(parse("*BOUNDARY"), int):
        free[(i - 1) * 3 + k - 1 : (i - 1) * 3 + l] = False
    for i, k, v in parse("*CLOAD"):
        f[(int(i) - 1) * 3 + int(k) - 1] += float(v)
    u = np.zeros(n)
    u[free] = spsolve(A[free][:, free], f[free])
    return u.reshape(-1, 3)


if __name__ == "__main__":
    rows = []
    with cwd(Path("results/beam_vv")):
        for cant in [False, True]:
            result = beam(cant)
            path = Path("models") / ("cantilever" if cant else "simple")
            text = (path / "main.inp").read_text()
            ref = next(dat(path / "main.dat"))[:, 1:]
            for solver in ["scipy", "ITERATIVE SCALING", "ITERATIVE CHOLESKY"]:
                start = time.monotonic()
                if solver == "scipy":
                    u = independent(text)
                else:
                    p = path / solver.replace(" ", "_")
                    p.mkdir(exist_ok=True)
                    (p / "main.inp").write_text(
                        text.replace("*STATIC", "*STATIC,SOLVER=" + solver)
                    )
                    run(p)
                    u = next(dat(p / "main.dat"))[:, 1:]
                rows.append(
                    dict(
                        cant=cant,
                        solver=solver,
                        seconds=time.monotonic() - start,
                        relative_L2=np.linalg.norm(u - ref) / np.linalg.norm(ref),
                        **result
                    )
                )
                print(rows[-1])
    pd.DataFrame(rows).to_csv("docs/results/beam_vv.csv", index=False)
