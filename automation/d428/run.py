"""Two-file vertical nonlinear study. Executed with pinned StandFEM as cwd."""

import csv, json, os, re, shutil, sys
from pathlib import Path
import gmsh as g
import numpy as np
import yaml

sys.path.insert(0, str(Path.cwd()))
from src import jobs, accelerated426 as nl
from src.connect import build

nl.sizes.update(D=(20, 4.5, 2.0), E=(18, 4, 1.8))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def conditions(p):
    d = yaml.safe_load(p.read_text(encoding="utf8"))
    d.pop("design")
    require(
        isinstance(d, dict)
        and set(d)
        == set(
            "mesh material preload_N retained permanent_N diameter_mm loads".split()
        ),
        "Unexpected or missing condition",
    )
    require(
        d["mesh"] in nl.sizes and d["material"] in ["orthotropic", "isotropic"],
        "mesh/material",
    )

    def num(v, low, high):
        return type(v) in [int, float] and low <= v <= high

    require(
        num(d["preload_N"], 10, 500)
        and num(d["permanent_N"], 0, 3000)
        and num(d["diameter_mm"], 30, 250),
        "load or diameter",
    )
    r = d["retained"]
    require(
        type(r) == list
        and 1 <= len(r) <= 5
        and all(num(k, 0.1, 1) for k in r)
        and len(set(r)) == len(r),
        "retained",
    )
    cases = d["loads"]
    require(
        type(cases) == list
        and 1 <= len(cases) <= 12
        and all(
            type(k) == str
            and (
                k == "LC11"
                or re.fullmatch(
                    "(center|uniform|front|offset|corner)[1-9][0-9]{0,3}", k
                )
            )
            for k in cases
        )
        and len(set(cases)) == len(cases),
        "vertical loads only",
    )
    return d


def inspect_step(path, design):
    g.initialize([], interruptible=False)
    g.option.setNumber("General.Terminal", 0)
    try:
        o = g.model.occ
        solids = o.importShapes(str(path))
        o.synchronize()
        require(len(solids) == 12, "Expected 4 boards + 8 brackets, no screw solids")
        solids.sort(key=lambda t: -o.getMass(*t))
        center = lambda t: np.array(o.getCenterOfMass(*t))
        boards = sorted(solids[:4], key=lambda t: center(t)[2])
        parts = dict(
            Oak=boards[-1],
            Bottom=boards[0],
            SideL=min(boards[1:3], key=lambda t: center(t)[0]),
            SideR=max(boards[1:3], key=lambda t: center(t)[0]),
        )
        box = lambda t: np.asarray(o.getBoundingBox(*t)).reshape(2, 3)

        # OCC may expand bounds using Bezier control polygons at the recess.
        def board_limits(t):
            xyz = np.array(
                [
                    o.getCenterOfMass(*e) if e[0] else g.model.getValue(*e, [])
                    for e in g.model.getBoundary([t], oriented=False, recursive=True)
                ]
            )
            return np.vstack((xyz.min(0), xyz.max(0)))

        top, bottom = board_limits(parts["Oak"]), board_limits(parts["Bottom"])
        require(
            np.allclose(
                [top[0, 2], top[1, 2], bottom[0, 2], bottom[1, 2]],
                [820, 850, 150, 180],
                atol=0.001,
                rtol=0,
            ),
            "D4 family only: board thickness 30 and Z 150..850",
        )
        require(
            np.allclose(top[:, :2], [[-350, -450], [350, 0]], atol=0.001, rtol=0),
            "Expected 700x450 and original axes",
        )
        grouped = {}
        for t in solids[4:]:
            x, y, z = center(t)
            key = (
                ("Upper" if z > 500 else "Lower")
                + ("R" if x > 0 else "L")
                + ("Front" if y < -225 else "Rear")
            )
            require(key not in grouped, "Duplicate bracket " + key)
            grouped[key] = t
        pattern = {}
        for side in ["L", "R"]:
            for depth in ["Front", "Rear"]:
                for end in ["Upper", "Lower"]:
                    name = end + side + depth
                    t = parts[name] = grouped[name]
                    sign = 1 if side == "R" else -1
                    up = end == "Upper"
                    origin = np.array(
                        [
                            sign * (320 if up else 207.150732346582),
                            box(t)[:, 1].mean(),
                            820 if up else 180,
                        ]
                    )
                    a = np.radians(10)
                    axes = [
                        np.array([-sign, 0, 0]),
                        (-1 if up else 1) * np.array([sign * np.sin(a), 0, np.cos(a)]),
                    ]
                    holes = [[], []]
                    for _, face in g.model.getBoundary([t], oriented=False):
                        if g.model.getType(2, face) != "Cone":
                            continue
                        rings = sorted(
                            [
                                (o.getMass(*e) / np.pi, e)
                                for e in g.model.getBoundary(
                                    [(2, face)], oriented=False
                                )
                                if g.model.getType(*e) == "Circle"
                            ]
                        )
                        require(len(rings) == 2, "Countersink circles required")
                        (hole, _), (sink, rim) = rings
                        pt = center(rim) - origin
                        dy = pt[1]
                        pt[1] = 0
                        idx = int(abs(pt[2]) > 0.01)
                        station = pt @ axes[idx]
                        require(
                            station > 0
                            and np.linalg.norm(pt - station * axes[idx]) < 0.01,
                            "Bend origin or 10 degree angle mismatch",
                        )
                        holes[idx].append([station, dy, hole, sink])
                    spec = design[end]
                    if depth == "Rear" and spec.get("mirror_rear", False):
                        spec = dict(spec, xy=[[a, -b] for a, b in spec["xy"]])
                    for wing in holes:
                        ref = sorted(
                            [
                                list(xy)
                                + [1.1 * spec["diameter"], 2 * spec["diameter"]]
                                for xy in spec["xy"]
                            ]
                        )
                        require(
                            2 <= len(wing) <= 6
                            and len(wing) == len(ref)
                            and np.allclose(
                                sorted(np.round(wing, 4).tolist()), ref, atol=0.005
                            ),
                            "Hole mismatch " + name,
                        )
                    pattern[name] = dict(
                        stations=[x for x, y in spec["xy"]],
                        offsets=[y for x, y in spec["xy"]],
                        diameter=spec["diameter"],
                        t=spec["t"],
                    )
        manifest = {
            n: dict(
                volume=o.getMass(*t),
                cog=center(t).tolist(),
                min=box(t)[0].tolist(),
                max=box(t)[1].tolist(),
            )
            for n, t in parts.items()
        }
        return manifest, pattern
    finally:
        g.finalize()


def run(folder, out):
    src = folder / "model.step"
    cond = folder / "conditions.yaml"
    cfg = conditions(cond)
    profile = os.getenv("CHECK", "standard")
    if profile in ("B", "C", "D", "E"):
        cfg.update(mesh=profile, loads=["front1000"], retained=[0.30])
    if profile == "spectrum":
        cfg.update(
            loads=[
                "center300",
                "front500",
                "offset300",
                "uniform300",
                "LC11",
                "center1000",
            ],
            retained=[1],
        )
    if profile in ("creep", "native", "relaxed"):
        cfg.update(loads=[], retained=[1])
    if profile == "creep":
        from src.durcreep import state

        factor, ratio = state(3650, "indoor")
        cfg.update(preload_N=float(cfg["preload_N"] * ratio), wood=float(factor))
    design = yaml.safe_load(cond.read_text())["design"]
    parts, holes = inspect_step(src, design)
    out.mkdir(exist_ok=True, parents=True)
    meta = dict(
        model=folder.name,
        sha=os.getenv("GITHUB_SHA"),
        engine=os.getenv("ENGINE"),
        step=jobs.sha(src),
        conditions=jobs.sha(cond),
        solver=jobs.solver(),
        holes=holes,
        settings=cfg,
    )
    (out / "manifest.json").write_text(json.dumps(meta, indent=2))
    v = jobs.CACHE / "study" / jobs.key(meta)
    v.mkdir(parents=True, exist_ok=True)
    (v / "cad").mkdir(exist_ok=True)
    shutil.copyfile(src, v / "cad/stand.step")
    (v / "cad/parts.json").write_text(json.dumps(parts, indent=2))
    shutil.copyfile(v / "cad/parts.json", out / "parts.json")
    tpl = "d426"
    shutil.copytree(
        jobs.ROOT / "variants" / tpl / "config", v / "config", dirs_exist_ok=True
    )
    p = v / "config/study.yaml"
    st = yaml.safe_load(p.read_text())
    st["cad_screws"]["patterns"] = holes
    gp = v / "config/geometry.yaml"
    geo = yaml.safe_load(gp.read_text())
    geo["plate"]["thicknesses"] = {n: spec["t"] for n, spec in holes.items()}
    geo["plate"]["design"] = design
    gp.write_text(yaml.safe_dump(geo, sort_keys=False))
    p.write_text(yaml.safe_dump(st, sort_keys=False))
    jobs.variant = lambda _: v
    level = cfg["mesh"]
    h, s, d = nl.sizes[level]
    b = jobs.prepare(
        "study",
        "fine",
        cfg["material"],
        ["LC04"],
        dict(
            E=cfg.get("wood", 1.0),
            distribution=dict(radius=5.5),
            mesh_override=dict(fine=h, steel_mm=s, hole_mm=d),
        ),
    )
    with jobs.cwd(b):
        build("fine", "LC04")
    shutil.copyfile(b / "input.json", out / "resolved.json")
    rows = []
    title = [
        "## " + folder.name + " ｜ 鉛直荷重・底面固定",
        "",
        "STEP "
        + meta["step"][:12]
        + " / "
        + str(meta["sha"])
        + " / "
        + cfg["material"]
        + " / "
        + level,
        "",
        str(design),
        "",
        "|残存率|追加荷重|平均軸力 N|最大変位 mm|回転 °|鋼板 MPa|軸力 N|せん断 N|",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    initial = 0.0
    for fraction in dict.fromkeys([1] + cfg["retained"]):
        pre = cfg["preload_N"] if fraction == 1 else cfg["preload_N"] * fraction
        prev = None
        for tag in ["base"] + (cfg["loads"] if fraction in cfg["retained"] else []):
            target = initial * fraction if fraction != 1 and tag == "base" else None
            opts = dict(
                permanent_N=cfg["permanent_N"],
                diameter=cfg["diameter_mm"],
                tag=tag,
                offset_fraction=0.5,
                corner_inset_flat_mm=60,
                combined_uniform=4 / 9,
                clamp=target,
            )
            dest = nl.solve(
                b,
                level,
                "vertical_" + tag,
                pre=pre,
                law="tension",
                seat=True,
                prev=prev,
                durability=opts,
            )
            info = json.loads((dest / "info.json").read_text())
            require(
                info["minJ"] > 0
                and info["residual_N"] < 0.05
                and info["moment_Nmm"] < 1
                and info["floor"] < 1e-7,
                "Equilibrium or element validation failed",
            )
            with (dest / "fasteners.csv").open() as f:
                forces = [float(a["axial"]) for a in csv.DictReader(f)]
            assert len(forces) == sum(len(z["stations"]) * 2 for z in holes.values())
            avg = sum(forces) / len(forces)
            if tag == "base":
                prev = dest
                pre = info["preload_setting"]
                if fraction == 1:
                    initial = avg
                require(
                    initial > 0 and abs(initial * fraction - avg) < 0.003,
                    "Clamp target not reached",
                )
            info.update(retained=fraction, load=tag, case=tag, avg_N=avg)
            rows.append(info)
            path = out / str(fraction) / tag
            path.mkdir(parents=True, exist_ok=True)
            for file in ["fasteners.csv", "history.csv", "contact.csv"]:
                shutil.copyfile(dest / file, path / file)
            if profile not in ("creep", "native", "relaxed", "B", "C", "D", "E"):
                if tag == "base" and fraction == 1:
                    shutil.copyfile(dest / "split.npz", out / "split.npz")
                shutil.copyfile(dest / "solution.npz", path / "solution.npz")
            with (out / "comparison.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(info))
                w.writeheader()
                w.writerows(rows)
            title.append(
                "|{retained:.1%}|{load}|{avg_N:.2f}|{umax:.4f}|{rotation:.4f}|{steel:.2f}|{T:.2f}|{V:.2f}|".format(
                    **info
                )
            )
            (out / "report.md").write_text(
                "\n".join(title)
                + "\n\n等価締結モデル。計算成功は耐力保証を意味しません。\n",
                encoding="utf8",
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
