from .mesh import cfg
import numpy as np, sys
from pathlib import Path

faces = np.array(
    [[0, 2, 1, 6, 5, 4], [0, 1, 3, 4, 8, 7], [1, 2, 3, 5, 9, 8], [2, 0, 3, 6, 7, 9]]
)


def skin(e, p):
    t = e[:, faces].reshape(-1, 6)
    key = np.sort(t[:, :3], axis=1)
    _, idx, counts = np.unique(key, axis=0, return_index=True, return_counts=True)
    ids = idx[counts == 1]
    return t[ids], p[ids // 4]


def patch(x, t, c):
    if "polygon" in c or c.get("consistent"):
        from .regions import region

        return region(x, t, c)
    # integrate with equal area subtriangles and positive mid-edge lumping
    a = x[t[:, :3]]
    area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) * 0.5
    if "xy" in c:
        n = 24
        uv = np.array(
            [
                [(i + s) / n, (j + s) / n]
                for s in [1 / 3, 2 / 3]
                for i in range(n)
                for j in range(n)
                if i + j + 2 * s < n
            ]
        )
        pts = np.einsum("ik,jkl->jil", np.c_[1 - uv.sum(1), uv], a[:, :, :2])
        area *= np.mean(
            np.linalg.norm(pts - c["xy"], axis=2) <= c["diameter"] / 2, axis=1
        )
    assert area.sum() > 0
    w = np.bincount(
        t[:, 3:].flatten(), weights=np.repeat(area / 3, 3), minlength=len(x)
    )
    return w / w.sum(), area.sum()


def deck(level, fixed=False, ortho=False):
    folder = Path("results") / level
    D = np.load(folder / "mesh.npz")
    x, e, p, names = [D[k] for k in ("x", "e", "p", "names")]
    mat = cfg("materials")
    geo = cfg("geometry")
    bc = cfg("boundary")
    loads = cfg("loads")
    if ortho or "material_model" in geo:
        from .wood import apply

        modes = (
            dict(oak="orthotropic", rubber="orthotropic")
            if ortho
            else geo["material_model"]
        )
        apply(
            mat, geo, modes, geo.get("modulus_factor", 1.0), geo.get("swap_all", False)
        )
    t, tp = skin(e, p)
    top = t[(names[tp] == loads["surface"]) & (x[t, 2].min(1) > x[:, 2].max() - 1e-4)]
    floor = np.unique(t[x[t, 2].max(1) < bc["floor"] + 1e-4])

    def nearest(q):
        return floor[np.linalg.norm(x[floor, :2] - q, axis=1).argmin()]

    l, r = nearest(x[:, :2].min(0)), nearest([x[:, 0].max(), x[:, 1].min()])
    assert x[r, 0] > x[l, 0]
    root = folder / ("fixed" if fixed or bc["support"] == "fixed" else "minimal")
    root.mkdir(exist_ok=True)

    def save(name, txt):
        (root / (name + ".inp")).write_text(txt.strip() + "\n", encoding="ascii")

    def ids(v):
        return "".join(
            ",".join(str(int(i) + 1) for i in v[j : j + 12]) + "\n"
            for j in range(0, len(v), 12)
        )

    with (root / "mesh.inp").open("w") as f:
        f.write("*NODE,NSET=ALLN\n")
        for j, (a, b, c) in enumerate(x):
            f.write(f"{j + 1},{a:.10g},{b:.10g},{c:.10g}\n")
        for j, n in enumerate(names):
            f.write("*ELEMENT,TYPE=C3D10,ELSET=" + n + "\n")
            for k in np.where(p == j)[0]:
                f.write(str(k + 1) + "," + ids(e[k]))
        f.write(
            "*ELSET,ELSET=ALLE\n"
            + ids(np.arange(len(e)))
            + "*NSET,NSET=FLOOR\n"
            + ids(floor)
            + "*NSET,NSET=LOADFACE\n"
            + ids(np.unique(top))
        )
    materials = sections = orient = ""
    for key in sorted(set(geo["parts"].values())):
        m = mat[key]
        materials += f"*MATERIAL,NAME={key}\n*DENSITY\n{m['rho']}\n"
        if "engineering" in m:
            v = [f"{q:.10g}" for q in m["engineering"]]
            assert len(v) == 9
            materials += (
                "*ELASTIC,TYPE=ENGINEERING CONSTANTS\n"
                + ",".join(v[:8])
                + "\n"
                + v[8]
                + "\n"
            )
        else:
            materials += f"*ELASTIC\n{m['E']},{m['nu']}\n"
    for n in names:
        key = next(val for k, val in geo["parts"].items() if n.startswith(k))
        sections += f"*SOLID SECTION,ELSET={n},MATERIAL={key}"
        if "engineering" in mat[key]:
            u = geo["axes"].get(n, [0, 0, 1, 0, 1, 0])
            orient += (
                f"*ORIENTATION,NAME=G{n}\n" + ",".join(f"{v:.11g}" for v in u) + "\n"
            )
            sections += ",ORIENTATION=G" + n
        sections += "\n"
    save("sections", sections)
    save("materials", materials)
    save("orientations", orient or "** isotropic")
    save("contacts", "** shared nodes, no slip or separation")
    save("connections", "** conformal fragment")
    save(
        "boundary",
        "*BOUNDARY\n"
        + (
            "FLOOR,1,3"
            if fixed or bc["support"] == "fixed"
            else f"FLOOR,3,3\n{l + 1},1,2\n{r + 1},2,2"
        ),
    )
    save(
        "outputs",
        "*NODE FILE\nU,RF\n*EL FILE\nS,E\n*NODE PRINT,NSET=ALLN\nU,RF\n*EL PRINT,ELSET=ALLE,GLOBAL=YES\nS,ENER",
    )
    cases = ""
    meta = {}
    for name, c in loads["cases"].items():
        items = c.get("parts", [c])
        F = np.zeros(3)
        w = np.zeros(len(x))
        A = 0.0
        for item in items:
            q, area = patch(x, top, item)
            force = np.array(item["F"])
            if np.linalg.norm(np.cross(F, force)) > 1e-7:
                raise ValueError("Nonparallel combination")
            w += q * (np.linalg.norm(force) or 1)
            F += force
            A += area
        w /= w.sum()
        meta[name] = dict(area=A, xyz=w @ x, F=F, moment=np.cross(w @ x, F))
        cases += f"** {name}\n*STEP\n*STATIC\n*DLOAD,OP=NEW\nALLE,GRAV,{loads['gravity']},0.,0.,-1.\n*CLOAD,OP=NEW\n"
        for j in np.flatnonzero(w):
            for axis in np.flatnonzero(F):
                cases += f"{j + 1},{axis + 1},{w[j] * F[axis]:.10g}\n"
        if not any(F):
            cases += f"{l + 1},1,0.\n"
        cases += "*INCLUDE,INPUT=outputs.inp\n*END STEP\n"
    save("loadcases", cases)
    save(
        "main",
        "*HEADING\nStand\n"
        + "".join(
            "*INCLUDE,INPUT=" + s + ".inp\n"
            for s in "mesh materials orientations sections connections contacts boundary loadcases".split()
        ),
    )
    import json

    (root / "loads.json").write_text(
        json.dumps(meta, default=lambda a: a.tolist(), indent=2)
    )
    return root


if __name__ == "__main__":
    deck(sys.argv[1], "fixed" in sys.argv)
