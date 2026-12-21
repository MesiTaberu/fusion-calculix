from pathlib import Path
import numpy as np, gmsh as g, json, yaml, shutil
import ezdxf

SRC = Path(".femcache/engine/variants/v03_6100")


def cad(dest, design, holes=True, depth=14):
    g.initialize([], interruptible=False)
    g.option.setNumber("General.Terminal", 0)
    o = g.model.occ
    try:
        v = o.importShapes(str(SRC / "cad/stand.step"))
        o.synchronize()
        names = list(json.loads((SRC / "cad/parts.json").read_text()))
        wood = []
        for part in v[:4]:
            (face,) = [
                f
                for f in g.model.getBoundary([part], oriented=False)
                if abs(o.getCenterOfMass(*f)[1]) < 1e-5
            ]
            wood.extend([f for f in o.extrude(o.copy([face]), 0, -450, 0) if f[0] == 3])
        o.remove(v, recursive=True)
        steel = []
        cuts = []
        pilots = []
        Y = np.array([0.0, 1.0, 0.0])

        def extrude(path, vec):
            pts = [
                o.addPoint(*p) if type(p) != tuple else tuple(o.addPoint(*x) for x in p)
                for p in path
            ]
            now = pts[0]
            edges = []
            for p in pts[1:] + [pts[0]]:
                if type(p) == tuple:
                    edges.append(o.addCircleArc(now, *p))
                    now = p[1]
                else:
                    edges.append(o.addLine(now, p))
                    now = p
            face = o.addPlaneSurface([o.addCurveLoop(edges)])
            return [f for f in o.extrude([(2, face)], *vec) if f[0] == 3]

        counts = []
        for n in names[4:]:
            spec = design[n[:5]]
            L, R, b, waist, r = spec["profile"]
            t = spec["t"]
            W = 2 * R
            D = spec["diameter"]
            bore = 7.8 if D == 5 else 8.8
            counts.append(2 * len(spec["xy"]))
            up = n.startswith("Upper")
            sign = 1 if n[5] == "R" else -1
            d = -1 if up else 1
            O = np.array(
                [
                    sign * (320 if up else 207.150732346582),
                    -450 + spec["front"] if "Front" in n else -spec["rear"],
                    820 if up else 180,
                ]
            )
            h = np.deg2rad(10)
            A = np.array([-sign, 0, 0])
            B = d * np.array([sign * np.sin(h), 0, np.cos(h)])
            N = np.array([0, 0, d])
            M = np.array([-sign * np.cos(h), 0, np.sin(h)])
            corner = -t * (M + N) / (1 + M @ N)
            plate = extrude(
                [
                    O - R * Y + q
                    for q in (
                        A * 8,
                        np.zeros(3),
                        B * 8,
                        B * 8 - t * M,
                        corner,
                        A * 8 - t * N,
                    )
                ],
                W * Y,
            )
            if holes:
                o.remove(plate, recursive=True)
                Rb = spec["ri"]
                k = Rb / np.tan(np.radians(40 if up else 50))
                Q = O - R * Y
                C = Q + A * k + N * Rb
                plate = extrude(
                    [
                        Q + A * 8,
                        Q + A * k,
                        (C, Q + B * k),
                        Q + B * 8,
                        Q + B * 8 - M * t,
                        Q + B * k - M * t,
                        (C, Q + A * k - N * t),
                        Q + A * 8 - N * t,
                    ],
                    W * Y,
                )
            for u, vv in [(A, N), (B, M)]:
                p = lambda l, w: O + u * l + Y * w
                if "tip_radius" in spec:
                    a = spec["tip_radius"]
                    assert 0 < a < R and L - a > 8
                    pts = [
                        o.addPoint(*p(x, y))
                        for x, y in [
                            (8, R),
                            (L - a, R),
                            (L, R - a),
                            (L, a - R),
                            (L - a, -R),
                            (8, -R),
                        ]
                    ]
                    edges = [
                        o.addCircleArc(
                            pts[i],
                            o.addPoint(*p(L - a, (R - a) * (1 if i == 1 else -1))),
                            pts[i + 1],
                        )
                        if i in (1, 3)
                        else o.addLine(pts[i], pts[(i + 1) % 6])
                        for i in range(6)
                    ]
                else:
                    Xs = 8 + (L - 8) * np.array([0, 0.4, 0.7, 0.9, 1, 1])
                    Ys = [R, R, b, waist, r, 0]
                    if "boundary" in spec:
                        from automation.d429.search import poles

                        Xs, Ys = poles(spec)
                    curve = o.addBSpline if "boundary" in spec else o.addBezier
                    upper = [o.addPoint(*p(i, j)) for i, j in zip(Xs, Ys)]
                    lower = [
                        o.addPoint(*p(i, -j)) for i, j in zip(Xs[:-1], Ys[:-1])
                    ] + [upper[-1]]
                    edges = [
                        curve(upper),
                        curve(lower[::-1]),
                        o.addLine(lower[0], upper[0]),
                    ]
                surface = o.addPlaneSurface([o.addCurveLoop(edges)])
                wing = [k for k in o.extrude([(2, surface)], *(-t * vv)) if k[0] == 3]
                plate = o.fuse(plate, wing)[0]
                if holes:
                    for l, w in spec["xy"]:
                        q = p(l, -w if "Rear" in n and spec.get("mirror_rear") else w)
                        cuts.append(
                            [
                                o.addCylinder(*(q + vv), *(-(t + 2) * vv), 0.55 * D),
                                o.addCone(*q, *(-0.45 * D * vv), D, 0.55 * D),
                            ]
                        )
                        pilots.append(
                            (3, o.addCylinder(*(q - t * vv), *(-depth * vv), bore / 2))
                        )
            assert len(plate) == 1
            steel += plate
        wood = o.cut(wood, steel, removeTool=False)[0]
        if holes:
            wood = o.cut(wood, pilots)[0]
            for i in range(8):
                for bore, cone in cuts[sum(counts[:i]) : sum(counts[: i + 1])]:
                    for tool in [bore, cone]:
                        (piece,) = o.cut([steel[i]], [(3, tool)])[0]
                        steel[i] = piece
        assert len(wood) == 4
        o.synchronize()
        data = {}
        for part in wood + steel:
            cog = o.getCenterOfMass(*part)
            name = (
                names[(wood + steel).index(part)]
                if part in steel
                else (
                    "Oak"
                    if cog[2] > 800
                    else (
                        "Bottom" if cog[2] < 180 else "SideL" if cog[0] < 0 else "SideR"
                    )
                )
            )
            box = o.getBoundingBox(*part)
            data[name] = dict(
                volume=o.getMass(*part), cog=cog, min=box[:3], max=box[3:]
            )
        assert len(g.model.getEntities(3)) == len(data) == 12
        dest.mkdir(exist_ok=True, parents=True)
        (dest / "parts.json").write_text(
            json.dumps({k: data[k] for k in names}, indent=2)
        )
        g.write(str(dest / "stand.step"))
        print("mass", sum(data[k]["volume"] for k in names[4:]) * 7.85e-6, flush=True)
    finally:
        g.finalize()


def drawing(spec, path):
    L, R, b, w, r = spec["profile"]
    doc = ezdxf.new("R2010")
    doc.units = 4
    m = doc.modelspace()
    from math import comb

    points = []
    for t in np.linspace(0, 1, 151):
        X = 8 + (L - 8) * (2 * t - t * t)
        Y = sum(
            y * comb(5, i) * (1 - t) ** (5 - i) * t**i
            for i, y in enumerate([R, R, b, w, r, 0])
        )
        points.append((X, Y))
    if "boundary" in spec:
        from automation.d429.search import outline

        points = list(zip(*outline(spec)))
    if "tip_radius" in spec:
        a = spec["tip_radius"]
        m.add_line((0, R), (0, -R))
        m.add_line((L, R - a), (L, a - R))
        for sign in [-1, 1]:
            m.add_line((0, sign * R), (L - a, sign * R))
            m.add_arc((L - a, sign * (R - a)), a, 90 * min(sign, 0), 90 * max(sign, 0))
    else:
        m.add_lwpolyline(
            [(0, R)] + points + [(x, -y) for x, y in points[-2::-1]] + [(0, -R)],
            close=True,
        )
    for xy in spec["xy"]:
        for factor, layer in [(0.55, "DRILL"), (1, "CSK")]:
            m.add_circle(xy, spec["diameter"] * factor, dxfattribs={"layer": layer})
    m.add_text("mm / single leg reference / not flat blank", height=2).set_placement(
        (0, -R - 5)
    )
    doc.saveas(path)


def export(dest, design):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(Path("studies/d427e/conditions.yaml").read_text())
    cfg["design"] = design
    (dest / "conditions.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    if not (dest / "model.step").exists():
        cad(dest, design)
        (dest / "stand.step").rename(dest / "model.step")
    for name in design:
        drawing(design[name], dest / (name + ".dxf"))


def baseline():
    b = dict(
        profile=[101, 25, 13, 13, 11.5],
        t=6,
        ri=6,
        front=90,
        rear=90,
        diameter=6,
        xy=[[21, 13], [21, -13], [68.5, -1.5]],
    )
    return dict(Upper=b, Lower=b.copy())


if __name__ == "__main__":
    from copy import deepcopy

    src = Path("studies/d427e/model.step")
    folder = Path("trials/reference")
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, folder / "model.step")
    export(folder, baseline())
    for name, xy in [("plus", [[46, 0]]), ("minus", [])]:
        v = deepcopy(baseline())
        for s in v.values():
            s["xy"] = s["xy"] + xy if xy else s["xy"][:2]
        export("trials/" + name, v)
