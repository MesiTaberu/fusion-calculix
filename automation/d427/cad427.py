from pathlib import Path
import numpy as np, pandas as pd, gmsh as g, json, yaml, shutil, sys
SRC=Path('engine/variants/v03_6100')
def cad(dest, design, t=6, holes=True, bore=8.8, depth=14):
    L,R,b,waist,r,a,y,c,z,tip,v0=design
    W=2*R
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
                Xs=8+(L-8)*np.array([0,.4,.7,.9,1,1])
                Ys=[R,R,b,waist,r,0]
                upper=[o.addPoint(*p(i,j)) for i,j in zip(Xs,Ys)]
                lower=[o.addPoint(*p(i,-j)) for i,j in zip(Xs[:-1],Ys[:-1])]+[upper[-1]]
                edges=[o.addBezier(upper),o.addBezier(lower[::-1]),o.addLine(lower[0],upper[0])]
                surface=o.addPlaneSurface([o.addCurveLoop(edges)])
                wing=[k for k in o.extrude([(2,surface)],*(-t*vv)) if k[0]==3]
                plate = o.fuse(plate, wing)[0]
                if holes:
                    for l, w in [(a, y), (c, z), (tip, v0)]:
                        q = p(l, w)
                        cuts.append(
                            [
                                o.addCylinder(*(q + vv), *(-(t + 2) * vv), 3.3),
                                o.addCone(*q, *(-2.7 * vv), 6, 3.3),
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



if __name__=='__main__':
    df=pd.concat([pd.read_csv('docs/results/d427/'+n+'.csv') for n in ['screen','long']],ignore_index=True)
    rank=int(sys.argv[1]) if len(sys.argv)>1 else 1
    cad(Path('variants/d427-'+str(rank)+'/cad'),df.iloc[rank-1,:11].values)
