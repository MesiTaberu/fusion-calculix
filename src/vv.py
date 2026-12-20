"""Vertical V&V on the selected 6 x 30 x 100 bracket."""

from pathlib import Path
import argparse, json, re
import pandas as pd
import numpy as np
import psutil
from .jobs import CACHE, prepare, compute
from .metrics import extract
from .deck import skin
from .post import vm

CASES = ["LC04", "LC01", "LC02", "LC03", "LC11", "LC05"]
LEVELS = {
    "F0": (24, 12.48),
    "A": (20, 8),
    "B": (16, 5),
    "F1": (16, 3),
    "F2": (12, 2),
    "F3": (8, 1.5),
    "F4": (6, 1),
    "F5": (4, 0.75),
}
FACTORS = {
    "gap": {"gap": 0.1},
    "Nadir": {"nadir": True},
    "load": {"consistent": True},
    "hold": dict(gap=0.05, screw=0.75, E=0.85, contact=35),
    **{
        k + str(v): {k: v}
        for k, vs in dict(E=[0.7, 1.3], screw=[0.5, 2], contact=[10, 50]).items()
        for v in vs
    },
}


def center(x, e, u):
    t, _ = skin(e, np.zeros(len(e)))
    t = t[x[t, 2].min(1) > x[:, 2].max()-1e-4]
    mid=(x[t,:2].min((0,1))+x[t,:2].max((0,1)))/2
    a = x[t[:, :3], :2]
    q = np.linalg.solve(
        (a[:, 1:] - a[:, :1]).transpose(0, 2, 1), (mid - a[:, 0])[..., None]
    )[:, :, 0]
    l = np.c_[1 - q.sum(1), q]
    i = l.min(1).argmax()
    assert min(l[i]) >= -1e-6
    v = l[i]
    return np.r_[v * (2 * v - 1), 4 * v * np.roll(v, -1)] @ u[t[i], 2]


def row(base, case, model):
    f = base / "results/fine/joint" / case
    r = extract(base, "fine", "v03_6100", f)[0]
    a = np.load(f / "split.npz")
    x, e, p = [a[k] for k in ("x", "e", "p")]
    u = np.load(f / "solution.npz")
    s = vm(u["ip"][p >= 4]).ravel()
    v = x[e[p >= 4, :4]]
    weights = np.repeat(np.linalg.det(v[:, 1:] - v[:, :1]), 4)
    order = np.argsort(s)
    p95 = np.interp(0.95, np.cumsum(weights[order]) / weights.sum(), s[order])
    cp = pd.read_csv(f / "contact.csv")
    log = (f / "solver.log").read_text(errors="replace")
    assert (
        r["force_error"] < 0.01
        and r["moment_error"] < 1
        and r["contact_error"] <= 1e-6
        and not r["floor_error"]
    )
    return dict(
        model=model,
        job=base.name,
        center_mm=-center(x, e, u["u"]),
        p95=p95,
        bearing_N=cp.area @ cp.pressure,
        nnz_lower=int(re.search(r"lower triangular matrix elements\s+(\d+)", log)[1]),
        disk_MB=sum(q.stat().st_size for q in f.iterdir() if q.is_file()) / 1e6,
        **r,
    )


def solve(model, level, cases):
    h, s = LEVELS[level]
    est = {
        "F0": 0.7,
        "A": 1.2,
        "B": 3,
        "F1": 6.6,
        "F2": 25,
        "F3": 70,
        "F4": 200,
        "F5": 500,
    }[level]
    if psutil.virtual_memory().available / 2**30 < est + 2:
        raise MemoryError(f"{level} requires about {est} GiB + reserve")
    params = dict(FACTORS.get(model, {}))
    if model != "J0":
        params["distribution"] = {"radius": 4.5}
    if level != "F0":
        params["mesh_override"] = dict(fine=h, steel_mm=s)
    b = prepare("v03_6100", "fine", "orthotropic", cases, params)
    for c in cases:
        compute(b, "fine", "joint", c)
        yield row(b, c, model + "-" + level)


def report(rows, out):
    out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "vv.csv", index=False)
    keys = "center_mm max_norm rotation_deg pull_N shear_N p95 bearing_N".split()
    m = (
        df[(df.case == "LC04") & df.model.str.startswith("J1-")]
        .sort_values("dof")
        .set_index("model")
    )
    if len(m) > 1:
        delta = m[keys].pct_change() * 100
        delta.to_csv(out / "changes.csv")
        ok = delta.abs().le([0.5, 1, 1, 3, 3, 5, 3], axis=1)
        (ok.tail(2).all() & (len(m) >= 3)).rename("pass_two").to_csv(
            out / "convergence.csv"
        )
    lines = [
        "# 鉛直荷重 V&V",
        "底面固定・直交異方性、6×30×100 mm。数値検証用。実物妥当性は未確認。",
        "",
        "|モデル|荷重|自由度|中央沈下 mm|最大 mm|鋼最大 MPa|鋼P95 MPa|引抜 N|せん断 N|秒|最終RSS MiB|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            "|"
            + "|".join(
                str(round(r[k], 5)) if isinstance(r[k], float) else str(r[k])
                for k in "model case dof center_mm max_norm steel_ip_vm p95 pull_N shear_N seconds peak_mib".split()
            )
            + "|"
        )
    (out / "vv.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", default="standard")
    p.add_argument("--mesh", default="F0")
    p.add_argument("--joint", choices=["J0", "J1"], default="J1")
    p.add_argument("--cases", default="LC04")
    a = p.parse_args()
    cases = CASES if a.cases == "all" else a.cases.split(",")
    if not set(cases) <= set(CASES):
        raise ValueError(cases)
    specs = [(a.joint, a.mesh, cases)]
    if a.mode in ("convergence", "full_vv") or a.mesh == "adaptive":
        specs = [("J1", l, ["LC04"]) for l in ["F0", "A", "B", "F1"]]
    if a.mode == "regression":
        specs = [(j, "F0", cases) for j in ("J0", "J1")]
    if a.mode == "uncertainty":
        specs = [("J1", "F0", ["LC04"])]
    if a.mode in ("uncertainty", "full_vv"):
        specs.extend((j, "F0", ["LC04"]) for j in FACTORS)
    rows = []
    for spec in specs:
        for item in solve(*spec):
            rows.append(item)
            report(rows, Path("out/vv"))
