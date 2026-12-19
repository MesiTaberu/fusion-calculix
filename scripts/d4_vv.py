"""python -m scripts.d4_vv A=989093 B=9c846b"""

import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from src.metrics import extract
from src.vv_fields import GP, gauss_order
from src.post import vm
from src.interfaces import interfaces
from src.vv import center
import yaml

out = Path("results/D4_VV")
out.mkdir(exist_ok=True)
geo = yaml.safe_load(Path("variants/d4/config/geometry.yaml").read_text())


def evaluate(base, f):
    r = extract(base, "fine", "d4", f)[0]
    m = np.load(f / "split.npz")
    x, e, p, names = [m[k] for k in ("x", "e", "p", "names")]
    sol = np.load(f / "solution.npz")
    u, ip = sol["u"], sol["ip"]
    r["center_exact"] = float(center(x, e[p == 0], u))
    steel = p >= 4
    assert all(n.startswith(("Upper", "Lower")) for n in names[4:])
    order, err = gauss_order(x, e[steel], u, ip[steel], 205000, 0.30)
    r["stress_reconstruction_error"] = float(err)
    v = x[e[steel, :4]]
    xyz = (GP[order] @ v).reshape(-1, 3)
    w = np.repeat(np.linalg.det(v[:, 1:] - v[:, :1]) / 24, 4)
    s = vm(ip[steel]).ravel()
    part = p[steel].repeat(4)
    region = np.full(len(s), "wing", dtype="<U10")
    for i, j, N, b, a in interfaces(x, e, p, names, geo):
        if a is None:
            continue
        idx = np.flatnonzero(part == i)
        g = xyz[idx] - b - 6 * N
        q = g @ a
        k = 6 / np.tan(np.deg2rad(40 if names[i].startswith("Upper") else 50))
        # A point beyond either tangent belongs to that flat leg
        if j < 2:
            region[idx] = "bend"
        leg = q >= k
        region[idx[leg]] = "wing"
        dist = np.minimum(
            np.hypot(q - 16, abs(g[:, 1]) - 12), np.hypot(q - 65, g[:, 1])
        )
        dep = -g @ N
        for key, mask in [("sink", dep <= 2.25), ("bore", dep > 2.25)]:
            region[idx[leg & mask & (dist <= 7)]] = key
    for key in ("bend", "wing", "sink", "bore", "all"):
        ix = np.flatnonzero(region == key) if key != "all" else np.arange(len(s))
        a = ix[np.argsort(s[ix])]
        c = w[a].cumsum()
        r[key + "_vm"] = float(s[a[-1]])
        r[key + "_p99"] = float(s[a[np.searchsorted(c, c[-1] * 0.99)]])
        r[key + "_part"] = str(names[part[a[-1]]])
        r[key + "_xyz"] = " ".join("%.3f" % t for t in xyz[a[-1]])
    assert np.isclose(r["all_vm"], r["steel_ip_vm"])
    r["peak_zone"] = str(region[s.argmax()])
    return r


rows = []
for arg in sys.argv[1:]:
    label, prefix = arg.split("=")
    (base,) = Path(".femcache/jobs").glob(prefix + "*")
    for mark in sorted(base.glob("results/fine/joint/*/complete.json")):
        f = mark.parent
        dest = out / (label + "_" + f.name + ".json")
        if not dest.exists() or json.loads(dest.read_text())["job"] != base.name:
            row = dict(evaluate(base, f), job=base.name, mesh=label)
            dest.write_text(json.dumps(row, indent=2, default=float))
        rows.append(json.loads(dest.read_text()))
if rows:
    df = pd.DataFrame(rows)
    df.to_csv(out / "detail.csv", index=False)
    cols = "mesh case dof uz_abs rotation_deg steel_ip_vm bend_vm sink_vm bore_vm pull_N shear_N force_error moment_error".split()
    print(df[cols].round(5).to_string(index=False))
