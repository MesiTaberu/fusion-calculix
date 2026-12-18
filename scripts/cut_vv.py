"""Cut-boundary replay test. Original mesh, no transfer of stresses."""

import argparse
import numpy as np, pandas as pd
from pathlib import Path
from src.solve import run
from src.post import dat, vm


def replay(folder):
    m = np.load(folder / "split.npz")
    x, e, p, names = [m[k] for k in ("x", "e", "p", "names")]
    sol = np.load(folder / "solution.npz")
    u, ip = sol["u"], sol["ip"]
    cp = pd.read_csv(folder / "contact.csv")
    interfaces = np.unique(cp[["I", "J"]])
    rows = []
    for prefix in ["Upper", "Lower"]:
        ids = np.where(np.char.startswith(names[p], prefix))[0]
        peak = ids[vm(ip[ids]).max(1).argmax()]
        c = x[e[peak, :4]].mean(0)
        for radius in [25, 50]:
            pick = (p == p[peak]) & (
                np.linalg.norm(x[e[:, :4]].mean(1) - c, axis=1) < radius
            )
            nodes, conn = np.unique(e[pick], return_inverse=True)
            # Every interface node may carry MPC loads. Transfer exact traces there and at cuts.
            fixed = np.isin(nodes, np.union1d(e[~pick].ravel(), interfaces))
            dest = Path("results/cut") / (prefix + str(radius))
            dest.mkdir(exist_ok=True, parents=True)
            with (dest / "main.inp").open("w") as f:
                print("*NODE,NSET=N", file=f)
                for i, q in enumerate(x[nodes], 1):
                    print(i, *q, sep=",", file=f)
                print("*ELEMENT,TYPE=C3D10,ELSET=E", file=f)
                for i, q in enumerate(conn.reshape(-1, 10) + 1, 1):
                    print(i, *q, sep=",", file=f)
                print(
                    "*MATERIAL,NAME=S\n*ELASTIC\n205000.,0.3\n*DENSITY\n7.85e-9\n*SOLID SECTION,MATERIAL=S,ELSET=E\n*STEP\n*STATIC\n*BOUNDARY",
                    file=f,
                )
                for i in np.where(fixed)[0]:
                    for k, val in enumerate(u[nodes[i]], 1):
                        print(i + 1, k, k, f"{val:.12g}", sep=",", file=f)
                print(
                    "*DLOAD\nE,GRAV,9810.,0.,0.,-1.\n*NODE PRINT,NSET=N\nU\n*EL PRINT,ELSET=E\nS\n*NODE FILE\nU\n*END STEP",
                    file=f,
                )
            run(dest)
            stream = dat(dest / "main.dat")
            v = next(stream)[:, 1:]
            stress = next(stream)[:, 2:].reshape(-1, 4, 6)
            rows.append(
                dict(
                    part=names[p[peak]],
                    radius=radius,
                    free_nodes=sum(~fixed),
                    max_error_mm=abs(v - u[nodes]).max(),
                    vm_ref=vm(ip[peak]).max(),
                    vm_replay=vm(
                        stress[np.where(np.flatnonzero(pick) == peak)[0][0]]
                    ).max(),
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=Path)
    replay(a.parse_args().folder).to_csv("docs/results/cut.csv", index=False)
