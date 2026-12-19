"""Measure actual circular subdivisions at all 48 holes, compare declared CAD positions."""

from pathlib import Path
import numpy as np, pandas as pd, yaml, sys
from src.interfaces import interfaces

geo = yaml.safe_load(Path("variants/d4/config/geometry.yaml").read_text())
r = []
for arg in sys.argv[1:]:
    tag, prefix = arg.split("=")
    (job,) = Path(".femcache/jobs").glob(prefix + "*")
    m = np.load(job / "results/fine/mesh.npz")
    x, e, p, names = [m[k] for k in ("x", "e", "p", "names")]
    for i, j, N, b, a in interfaces(x, e, p, names, geo):
        if a is None:
            continue
        for l, y in [(16, 12), (16, -12), (65, 0)]:
            for kind, z, rad, part in [
                ("top", 0, 5, i),
                ("throat", 2.25, 2.75, i),
                ("exit", 6, 2.75, i),
                ("pilot", 22, 1.6, j),
            ]:
                u = x[np.unique(e[p == part, :4])] - b - (6 - z) * N - l * a - [0, y, 0]
                f = u[
                    (abs(u @ N) < 1e-5) & (abs(np.linalg.norm(u, axis=1) - rad) < 1e-5)
                ]
                ang = np.sort(np.arctan2(f[:, 1], f @ a))
                assert len(ang) >= 4
                theta = np.diff(np.r_[ang, ang[0] + 2 * np.pi]).max()
                r.append(
                    [
                        tag,
                        names[i],
                        names[j],
                        l,
                        y,
                        kind,
                        len(ang),
                        rad * (1 - np.cos(theta / 2)),
                    ]
                )
df = pd.DataFrame(r, columns="mesh plate face q y edge segments max_sag_mm".split())
assert (df.groupby(["mesh", "edge"]).size() == 48).all()
df.to_csv("results/D4_VV/circles.csv", index=False)
print(
    df.groupby(["mesh", "edge"]).agg({"segments": ["min", "max"], "max_sag_mm": "max"})
)
