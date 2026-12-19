"""Split conformal STEP mesh. Frictionless bearing patches and oriented screw groups."""

import numpy as np, sys, shutil, json
from .deck import skin, cfg, Path
from .solve import run
from .post import dat, vm
import pandas as pd


def build(level="coarse", case="LC04", stiff=False):
    base = Path("results") / level
    source = base / ("fixed" if cfg("boundary")["support"] == "fixed" else "minimal")
    target = base / ("stiff" if stiff else "joint") / case
    target.mkdir(parents=True, exist_ok=True)
    for f in source.glob("*.inp"):
        shutil.copyfile(f, target / f.name)
    raw = (
        (source / "loadcases.inp").read_text().split("** " + case)[1].split("** LC")[0]
    )
    (target / "loadcases.inp").write_text(
        raw.replace("*STATIC\n", "*STATIC\n1.,1.,1.e-5,1.\n")
    )
    D = np.load(base / "mesh.npz")
    x, e, p, names = [D[k] for k in ("x", "e", "p", "names")]
    plates = [i for i, name in enumerate(names) if name.startswith(("Upper", "Lower"))]
    assert (
        names[:4].tolist() == ["Oak", "Bottom", "SideL", "SideR"]
        and len(plates) == 8
        and len(names) in (12, 16)
    ), "Requires OakStand layout"
    # Assign one independent displacement field per solid, keep feet tied to bottom
    ix = []
    dup = []
    owners = {}
    es = e.copy()
    for j, n in enumerate(names):
        mapping = {}
        for k in np.unique(e[p == j]):
            if k not in owners:
                owners[k] = j
            if owners[k] == j or (n.startswith("Foot") and owners[k] == 1):
                mapping[k] = int(k)
            else:
                mapping[k] = len(x) + len(dup)
                dup.append(k)
        ix.append(mapping)
        es[p == j] = np.vectorize(mapping.get)(e[p == j])
    X = np.vstack([x, x[dup]])
    with (target / "mesh.inp").open("w") as f:
        f.write("*NODE,NSET=ALLN\n")
        for j, (a, b, c) in enumerate(X):
            f.write(f"{j + 1},{a:.10g},{b:.10g},{c:.10g}\n")
        for j, n in enumerate(names):
            f.write("*ELEMENT,TYPE=C3D10,ELSET=" + n + "\n")
            for k in np.where(p == j)[0]:
                f.write(str(k + 1) + "," + ",".join(map(str, es[k] + 1)) + "\n")
        f.write(
            "*ELSET,ELSET=ALLE"
            + (source / "mesh.inp").read_text().split("*ELSET,ELSET=ALLE")[1]
        )
    screw = cfg("study")["screw"]
    opts = cfg("study")["cad_screws"]
    distribution = cfg("study").get("distribution")
    refs, weights, equations = [], [], []
    slots = []
    patches = []
    profiles = cfg("study").get("seat_gaps", {})
    stations = opts["stations"]
    springs = []
    contact = []
    eid = len(e)

    def spring(lines, pairs, axis, k, ori, nonlinear=False):
        nonlocal eid
        name = "SP" + str(eid + 1)
        lines.append("*ELEMENT,TYPE=SPRING2,ELSET=" + name)
        for i, j in pairs:
            eid += 1
            lines.append(f"{eid},{i + 1},{j + 1}")
        lines.append("*SPRING,ELSET=" + name + ",ORIENTATION=" + ori)
        lines.append(f"{axis},{axis}")
        if nonlinear:
            lines.append(f"{k:.10f}")
        else:
            lines.append(f"{k:.10f}")

    def interface(i, j, normal, anchor, along=None):
        label = names[i] + "_" + names[j]
        # normal points from wood j into i
        ori = "P" + str(i) + "X" + str(j)
        springs.append(
            "*ORIENTATION,NAME="
            + ori
            + "\n"
            + ",".join(f"{q:.10f}" for q in normal)
            + ",0.,1.,0."
        )
        t, _ = skin(e[p == i], p[p == i])
        shared = np.array(list(set(ix[i]) & set(ix[j])))
        t = t[
            np.isin(t, shared).all(1)
            & (np.max(abs((x[t] - anchor) @ normal), axis=1) < 1e-4)
        ]
        if len(t) == 0:
            raise ValueError(label)
        a = x[t[:, :3]]
        areas = (
            np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) / 2
        )
        # positive lump using four subtriangles
        w = np.bincount(
            t.flatten(),
            weights=(areas[:, None] * np.array([1, 1, 1, 3, 3, 3]) / 12).ravel(),
            minlength=len(x),
        )
        ids = np.flatnonzero(w)
        pairs = lambda ids: [(ix[i][k], ix[j][k]) for k in ids]
        for k in ids:
            pair = pairs([k])
            spring(contact, pair, 1, screw["compression_N_mm3"] * w[k], ori, True)
            initial = 0.0
            if along is not None and label in profiles:
                initial = np.interp((x[k] - anchor) @ along, stations, profiles[label])
                if not np.isfinite(initial) or initial < 0:
                    raise ValueError("seat gap")
            patches.append([label, *pair[0], *normal, w[k], initial])
        if along is None:
            return
        # distributed footprint, one fastener per row. CAD 35 x 30 has no drilled holes.
        used = set()
        for row, q in enumerate(opts["stations"]):
            center = (
                anchor
                + q * along
                + np.array([0, opts.get("offsets", [0] * len(stations))[row], 0])
            )
            dist = np.linalg.norm(x[ids] - center, axis=1)
            sel = [ids[v] for v in np.argsort(dist) if ids[v] not in used][
                : opts["nodes"]
            ]
            assert len(sel) > 0
            used.update(sel)
            ka, kt = (1e5, 1e5) if stiff else (screw["axial"], screw["shear"])
            if distribution:
                from .distribution import fit, equation

                ixseat, coeff = fit(x[ids], w[ids], center, distribution["radius"])
                ns = ids[ixseat]
                I = len(X) + len(refs)
                for k in (i, j):
                    ref = len(X) + len(refs)
                    refs.append(center)
                    nodes = [ix[k][node] for node in ns]
                    equation(equations, ref, nodes, coeff)
                    weights.append([nodes, coeff.tolist()])
                for axis, K in enumerate([ka, kt, kt], 1):
                    spring(springs, [(I, I + 1)], axis, K, ori)
                slots.append(
                    [
                        label,
                        row,
                        I,
                        I + 1,
                        *normal,
                        ka,
                        kt,
                        *center,
                        np.linalg.norm(coeff @ x[ns] - center),
                    ]
                )
                continue
            for axis, K in enumerate([ka, kt, kt], 1):
                spring(springs, pairs(sel), axis, K / len(sel), ori)
            for k, (I, J) in zip(sel, pairs(sel)):
                slots.append(
                    [
                        label,
                        row,
                        I,
                        J,
                        *normal,
                        ka / len(sel),
                        kt / len(sel),
                        *x[k],
                        np.linalg.norm(x[k] - center),
                    ]
                )

    from .interfaces import interfaces

    for args in interfaces(x, e, p, names, cfg("geometry")):
        interface(*args)
    if refs:
        with (target / "mesh.inp").open("a") as f:
            print("*NODE", file=f)
            for n, q in enumerate(refs, len(X) + 1):
                print(n, *q, sep=",", file=f)
        springs.extend(equations)
        (target / "weights.json").write_text(json.dumps(weights))
        output = target / "outputs.inp"
        output.write_text(
            output.read_text()
            .replace("*NODE FILE", "*NODE FILE,NSET=ALLN")
            .replace("*EL FILE", "*EL FILE,NSET=ALLN")
        )
    (target / "connections.inp").write_text("\n".join(springs) + "\n")
    (target / "contacts.inp").write_text("\n".join(contact) + "\n")
    pd.DataFrame(
        slots, columns="label row I J nx ny nz ka kt x y z offset".split()
    ).to_csv(target / "slots.csv", index=False)
    if set(profiles) - {s[0] for s in slots}:
        raise ValueError("Unknown seat")
    pd.DataFrame(patches, columns="label I J nx ny nz area initial".split()).to_csv(
        target / "patches.csv", index=False
    )
    np.savez(target / "split.npz", x=X, e=es, p=p, names=names)
    print("split", len(X), eid, len(patches), flush=True)
    return target


def read(target):
    D = np.load(target / "split.npz")
    x, e, p = [D[k] for k in ("x", "e", "p")]
    records = list(dat(target / "main.dat"))
    U, R, S, H = records[-4:]
    u = U[:, 1:]
    assert np.array_equal(U[:, 0], np.arange(1, len(x) + 1))
    ip = S[:, 2:].reshape(-1, 4, 6)
    steel = np.array([n.startswith(("Upper", "Lower")) for n in D["names"]])
    stress = vm(ip[steel[p]]).max()
    df = pd.read_csv(target / "slots.csv")

    if (target / "weights.json").exists():
        refs = np.array(
            [
                np.array(w) @ u[ids]
                for ids, w in json.loads((target / "weights.json").read_text())
            ]
        )
        ext = np.vstack((u, refs))
    else:
        ext = u

    def disp(df):
        v = ext[df.I] - ext[df.J]
        N = df[["nx", "ny", "nz"]].values
        return v, N, (v * N).sum(1)

    v, N, ax = disp(df)
    df["axial"] = ax * df.ka
    df[["tx", "ty", "tz"]] = (v - ax[:, None] * N) * df.kt.values[:, None]
    group = df.groupby(["label", "row"])[["axial", "tx", "ty", "tz"]].sum()
    group["shear"] = np.linalg.norm(group[["tx", "ty", "tz"]], axis=1)
    group.to_csv(target / "fasteners.csv")
    cp = pd.read_csv(target / "patches.csv")
    v, N, d = disp(cp)
    d += cfg("study").get("gap_mm", 0.0) + cp.initial.values
    cp["gap"] = d
    cp["pressure"] = np.maximum(-d, 0) * cfg("study")["screw"]["compression_N_mm3"]
    cp.to_csv(target / "contact.csv", index=False)
    result = dict(
        top_mm=abs(u[x[:, 2] > x[:, 2].max() - 1e-4, 2]).max(),
        steel_vm=stress,
        pull_N=group.axial.max(),
        shear_N=group.shear.max(),
        opening=d.max(),
        pressure=cp.pressure.max(),
        max_offset=df.offset.max(),
    )
    np.savez(target / "solution.npz", u=u, ip=ip)
    print(result)
    (target / "summary.json").write_text(json.dumps(result, indent=2))


def iterate(target):
    # Contact active-set iteration. Inactive springs are removed completely.
    original = (target / "contacts.inp").read_text().splitlines()
    cp = pd.read_csv(target / "patches.csv")
    assert len(original) == 5 * len(cp)
    active = np.ones(len(cp), bool)
    log = []
    gap0 = cfg("study").get("gap_mm", 0.0) + cp.initial.values
    # preload term on active compression springs for finite initial clearance
    if gap0.any():
        active[:] = gap0 == 0
        loads = (target / "loadcases.inp").read_text()
        bias = (
            -gap0[:, None]
            * cfg("study")["screw"]["compression_N_mm3"]
            * cp.area.values[:, None]
            * cp[["nx", "ny", "nz"]].values
        )
    for step in range(35):
        if gap0.any():
            forces = np.zeros((int(max(cp.I.max(), cp.J.max())) + 1, 3))
            np.add.at(forces, cp.I.values[active], bias[active])
            np.add.at(forces, cp.J.values[active], -bias[active])
            extra = "".join(
                f"{i + 1},{k + 1},{forces[i, k]:.10g}\n"
                for i, k in zip(*np.nonzero(forces))
            )
            (target / "loadcases.inp").write_text(
                loads.replace(
                    "*INCLUDE,INPUT=outputs", extra + "*INCLUDE,INPUT=outputs"
                )
            )
        (target / "contacts.inp").write_text(
            "".join(line + "\n" for i, line in enumerate(original) if active[i // 5])
        )
        run(target)
        U = next(dat(target / "main.dat"))[:, 1:]
        gap = ((U[cp.I] - U[cp.J]) * cp[["nx", "ny", "nz"]].values).sum(1)
        gap += gap0
        new = np.where(abs(gap) < 1e-7, active, gap < 0)
        violation = np.max(np.where(active, np.maximum(gap, 0), np.maximum(-gap, 0)))
        log.append(
            [step, active.sum(), sum(active != new), violation, gap.min(), gap.max()]
        )
        print(log[-1], flush=True)
        pd.DataFrame(
            log, columns="iteration active changed violation min max".split()
        ).to_csv(target / "active.csv", index=False)
        if violation < 1e-6:
            return
        active = new
    raise ValueError("active set failed")


if __name__ == "__main__":
    target = build(sys.argv[1], sys.argv[2], "stiff" in sys.argv)
    iterate(target)
    read(target)
