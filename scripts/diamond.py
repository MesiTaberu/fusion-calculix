from pathlib import Path
import numpy as np, pandas as pd, gmsh as g, json, yaml, shutil, sys
from src import jobs, metrics
from src.vv import row

BASE = jobs.ROOT / "results/diamond"
BASE.mkdir(parents=True, exist_ok=True)
SRC = jobs.ROOT / "variants/v03_6100"


def shape(L, W, r):
    R = W / 2
    s = (R - r) / (L - r - 8)
    c = np.sqrt(1 - s * s)
    return R, s, c


def search():
    rows = []
    for L in range(65, 106, 5):
        for W in range(44, 85, 4):
            for r in (10, 12, 14):
                R, s, c = shape(L, W, r)
                if s >= 0.78:
                    continue
                q = np.linspace(0, L, 201)
                b = 2 * np.where(
                    q <= 8,
                    R,
                    np.where(
                        q < 8 + R * s,
                        np.sqrt(np.maximum(0, R * R - (q - 8) ** 2)),
                        np.where(
                            q < L - r + r * s,
                            (R - s * (q - 8)) / c,
                            np.sqrt(np.maximum(0, r * r - (q - L + r) ** 2)),
                        ),
                    ),
                )
                area = np.trapezoid(b, q)
                for a in range(16, 37, 4):
                    for y in range(12, int(R) - 8, 2):
                        # support distance to offset boundary of circle hull
                        edge = R - (
                            np.hypot(a - 8, y)
                            if (a - 8) / np.hypot(a - 8, y) <= s
                            else (a - 8) * s + y * c
                        )
                        if edge < 10:
                            continue
                        for z in range(L - 20, L - 9, 2):
                            if z - a < 32:
                                continue
                            for t in (4.5, 6):
                                mass = area * t * 16 * 7.85e-6
                                # rotational compliance: plate bending under three equal end forces plus screw group
                                M = (
                                    2 * np.maximum(a - q, 0) + np.maximum(z - q, 0)
                                ) / (2 * a + z)
                                C = np.trapezoid(
                                    12 * M**2 / (205000 * t**3 * b.clip(1)), q
                                ) + 1 / (2000 * (2 * a * a + z * z))
                                lever = 2 * (z - a) ** 2 / 3
                                score = (
                                    0.26 * mass / 2.33
                                    + 0.19 * C / 4e-7
                                    + 0.24 * 2000 / lever
                                    + 0.12 * 400 / (2 * y * y)
                                    + 0.19 * 1080 / (W * t * t)
                                )
                                rows.append(
                                    dict(
                                        L=L,
                                        W=W,
                                        r=r,
                                        a=a,
                                        y=y,
                                        z=z,
                                        t=t,
                                        mass=mass,
                                        edge=edge,
                                        C=C,
                                        score=score,
                                    )
                                )
    df = pd.DataFrame(rows).sort_values("score")
    df.to_csv(BASE / "grid.csv", index=False)
    print(len(df))
    for t in (4.5, 6):
        d = df[df.t == t]
        for m in (1.95, 2.32, 3.2):
            print(d[d.mass < m].head(1).to_string(index=False))


def cad(dest, L, W, r, a, y, z, t, holes=False, bore=3.2, depth=16):
    R, s, c = shape(L, W, r)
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

        for n in names[4:]:
            up = n.startswith("Upper")
            sign = 1 if n[5] == "R" else -1
            d = -1 if up else 1
            O = np.array(
                [
                    sign * (320 if up else 207.150732346582),
                    -360 if "Front" in n else -90,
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
                Rb = t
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
                D = L - r
                wing = extrude(
                    [
                        p(8, R),
                        (p(8, 0), p(8 + R * s, R * c)),
                        p(D + r * s, r * c),
                        (p(D, 0), p(D + r * s, -r * c)),
                        p(8 + R * s, -R * c),
                        (p(8, 0), p(8, -R)),
                    ],
                    -t * vv,
                )
                plate = o.fuse(plate, wing)[0]
                if holes:
                    for l, w in [(a, y), (a, -y), (z, 0)]:
                        q = p(l, w)
                        cuts.append(
                            [
                                o.addCylinder(*(q + vv), *(-(t + 2) * vv), 2.75),
                                o.addCone(*q, *(-2.25 * vv), 5, 2.75),
                            ]
                        )
                        pilots.append(
                            (3, o.addCylinder(*(q - t * vv), *(-depth * vv), bore/2))
                        )
            assert len(plate) == 1
            steel += plate
        wood = o.cut(wood, steel, removeTool=False)[0]
        if holes:
            wood = o.cut(wood, pilots)[0]
            for i in range(8):
                for bore, cone in cuts[6 * i : 6 * i + 6]:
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


def solve(name, L, W, r, a, y, z, t, level="medium"):
    dest = BASE / name
    cad(dest / "cad", L, W, r, a, y, z, t)
    shutil.copytree(SRC / "config", dest / "config", dirs_exist_ok=True)
    for key in ["geometry", "mesh", "study"]:
        p = dest / "config" / (key + ".yaml")
        obj = yaml.safe_load(p.read_text())
        if key == "geometry":
            obj["plate"].update(t=t, L=L, b=W)
        if key == "mesh":
            obj["steel_mm"] = 8 if level == "medium" else 5
        if key == "study":
            obj["cad_screws"].update(stations=[a, a, z], offsets=[y, -y, 0])
        p.write_text(yaml.safe_dump(obj, sort_keys=False))
    jobs.variant = metrics.variant = lambda v: dest
    cases = ["LC04", "LC11", "LC05"]
    b = jobs.prepare(
        name, level, "orthotropic", cases, {"distribution": {"radius": 4.5}}
    )
    print(b, flush=True)
    rows = []
    for case in cases:
        jobs.compute(b, level, "joint", case)
        f = b / "results" / level / "joint" / case
        rows.extend(metrics.extract(b, level, name, f))
        pd.DataFrame(rows).to_csv(dest / (level + ".csv"), index=False)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        search()
    else:
        solve(sys.argv[1], *map(float, sys.argv[2:9]), *sys.argv[9:])
