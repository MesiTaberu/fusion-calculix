import gmsh as g, numpy as np, json, yaml, sys
from pathlib import Path
from scipy.optimize import linear_sum_assignment


def cfg(name):
    return yaml.safe_load(Path("config/" + name + ".yaml").read_text(encoding="utf-8"))


def generate(level):
    c = cfg("geometry")
    parts = json.loads(Path(c["manifest"]).read_text())
    h = cfg("mesh")[level]
    out = Path("results") / level
    out.mkdir(exist_ok=True, parents=True)
    g.initialize([], interruptible=False)
    g.option.setNumber("General.Terminal", 0)
    try:
        m = g.model
        o = m.occ
        mesh = m.mesh
        v = o.importShapes(c["step"])
        o.synchronize()
        assert len(v) == len(parts)

        def desc(q):
            return [*o.getCenterOfMass(*q), o.getMass(*q) ** (1 / 3)]

        target = np.array([[*p["cog"], p["volume"] ** (1 / 3)] for p in parts.values()])
        cost = np.linalg.norm(target[:, None] - np.array(list(map(desc, v))), axis=-1)
        i, j = linear_sum_assignment(cost)
        print("STEP matching error", cost[i, j].max(), flush=True)
        assert cost[i, j].max() < 0.1
        v = [v[k] for k in j]
        _, mp = o.fragment(v[:1], v[1:])
        o.synchronize()
        assert all(len(x) == 1 for x in mp) and len(m.getEntities(3)) == len(v)
        V = [x[0][1] for x in mp]
        groups = {}
        for k, t in zip(parts, V):
            m.addPhysicalGroup(3, [t], name=k)
            groups.setdefault(
                next(val for key, val in c["parts"].items() if k.startswith(key)), []
            ).append(t)
        for k, tags in groups.items():
            m.addPhysicalGroup(3, tags, name="mat_" + k)
        for key, val in dict(
            MeshSizeFromPoints=1,
            MeshSizeExtendFromBoundary=0,
            MeshSizeFromCurvature=0,
            MeshSizeMax=h,
            MeshSizeMin=min(
                h * 0.2, cfg("mesh").get("steel_mm", h), cfg("mesh").get("hole_mm", h)
            ),
            ElementOrder=2,
            SecondOrderLinear=1,
            Algorithm3D=1,
        ).items():
            g.option.setNumber("Mesh." + key, val)
        steel = groups.get("Steel", [])
        if steel:
            field = mesh.field
            s = field.add("MathEval")
            field.setString(
                s,
                "F",
                str(
                    min(h * cfg("mesh")["local_ratio"], cfg("mesh").get("steel_mm", h))
                ),
            )
            r = field.add("Restrict")
            field.setNumber(r, "InField", s)
            field.setNumbers(r, "VolumesList", steel)
            field.setNumbers(
                r,
                "SurfacesList",
                list(
                    {abs(f) for t in steel for _, f in m.getBoundary([(3, t)], False)}
                ),
            )
            if "hole_mm" in cfg("mesh"):
                curves = [
                    tag
                    for _, tag in m.getEntities(1)
                    if m.getType(1, tag) == "Circle" and o.getMass(1, tag) < 32
                ]
                sf = field.add("MathEval")
                field.setString(sf, "F", str(cfg("mesh")["hole_mm"]))
                rr = field.add("Restrict")
                field.setNumber(rr, "InField", sf)
                field.setNumbers(rr, "CurvesList", curves)
                field.setNumbers(
                    rr,
                    "SurfacesList",
                    [
                        tag
                        for _, tag in m.getEntities(2)
                        if m.getType(2, tag) in ("Cone", "Cylinder")
                        and o.getMass(2, tag) < 250
                    ],
                )
                blend = field.add("Min")
                field.setNumbers(blend, "FieldsList", [r, rr])
                r = blend
            adaptive=cfg("mesh").get("hotspots",[])
            if adaptive:
                fields=[r]
                g.option.setNumber("Mesh.MeshSizeMin",1.25)
                for xyz in adaptive:
                    ball=field.add("Ball")
                    for axis,value in zip("XYZ",xyz):
                        field.setNumber(ball,axis+"Center",float(value))
                    for key,value in dict(Radius=6,Thickness=5,VIn=1.25,VOut=h).items():
                        field.setNumber(ball,key,value)
                    fields.append(ball)
                r=field.add("Min")
                field.setNumbers(r,"FieldsList",fields)
            field.setAsBackgroundMesh(r)
        mesh.generate(3)
        ids, x, _ = mesh.getNodes()
        x = x.reshape(-1, 3)
        lookup = np.zeros(ids.max() + 1, int)
        lookup[ids] = np.arange(len(ids))
        E = []
        P = []
        Q = []
        for i, t in enumerate(V):
            tags, conn = mesh.getElementsByType(11, t)
            e = lookup[conn].reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
            E.extend(e)
            P.extend([i] * len(e))
            Q.extend(mesh.getElementQualities(tags, "minSICN"))
        E = np.array(E)
        P = np.array(P)
        assert len(np.unique(E)) == len(x) and min(Q) > 0
        for j, (a, b) in enumerate([(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]):
            assert np.max(abs(x[E[:, 4 + j]] - (x[E[:, a]] + x[E[:, b]]) / 2)) < 1e-5
        print(len(x), len(E), np.percentile(Q, [0, 1, 50]))
        np.savez(out / "mesh.npz", x=x, e=E, p=P, names=list(parts), quality=Q)
        g.write(str(out / "mesh.msh"))
    finally:
        g.finalize()


if __name__ == "__main__":
    generate(sys.argv[1])
