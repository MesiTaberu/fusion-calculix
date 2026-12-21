"""P1 fixture generalized via Gmsh. Equal total 300 N for all bolt counts."""

from pathlib import Path
import sys, subprocess
import numpy as np, gmsh as g, yaml, pandas as pd
from scipy.spatial import cKDTree
from scipy.optimize import nnls

sys.path.insert(0, str(Path(".femcache/engine").resolve()))
from src.post import dat, vm
from .doe import out


def isolate(model, H, level, beso=0, folder=None, field=False):
    tmp = Path(".femcache/part") / model / str(level)
    tmp.mkdir(parents=True, exist_ok=True)
    src = Path("trials") / model if not folder else folder
    spec = yaml.safe_load((src / "conditions.yaml").read_text())["design"]["Upper"]
    holes = np.asarray(spec["xy"])
    t = spec["t"]
    g.initialize([], interruptible=False)
    g.option.setNumber("General.Terminal", 0)
    try:
        o = g.model.occ
        v = o.importShapes(str(src / "model.step"))
        keep = [
            p
            for p in v
            if o.getCenterOfMass(*p)[0] < -240
            and o.getCenterOfMass(*p)[1] < -300
            and o.getCenterOfMass(*p)[2] > 740
        ]
        assert len(keep) == 1
        o.remove([p for p in v if p not in keep], recursive=True)
        o.synchronize()
        mass = o.getMass(*keep[0]) * 0.00785
        g.write(str(tmp / "bracket.step"))
        for k, z in [
            ("MeshSizeMin", level * 0.45),
            ("MeshSizeMax", level),
            ("MeshSizeFromCurvature", 14),
            ("SecondOrderLinear", 1),
        ]:
            g.option.setNumber("Mesh." + k, z)
        mesh = g.model.mesh
        mesh.generate(3)
        mesh.setOrder(2)
        ids, xyz, _ = mesh.getNodes()
        x = np.zeros((int(max(ids)) + 1, 3))
        x[ids] = xyz.reshape(-1, 3)
        e, conn = mesh.getElementsByType(11)
        conn = conn.reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
        vol = mesh.getElementQualities(e, "volume")
        assert min(vol) > 0 and min(mesh.getElementQualities(e, "minDetJac")) > 0
    finally:
        g.finalize()
    u, v, z = (x + [320, 450 - spec["front"], 0]).T
    dist = np.linalg.norm(np.c_[u, v][:, None] - holes, axis=-1)
    forces = {}
    for j, pt in enumerate(holes):
        a = np.flatnonzero((abs(z - 820 - t) < 1e-5) & (dist[:, j] < 8))
        A = np.stack((np.ones(len(a)), u[a] - pt[0], v[a] - pt[1]))
        b = np.array([H / len(holes), 0, 0])
        loads = np.linalg.lstsq(A, b, rcond=None)[0]
        if min(loads) < 0:
            loads = nnls(A, b)[0]
        assert np.allclose(A @ loads, b)
        for i, w in zip(a, loads):
            forces[int(i)] = forces.get(int(i), 0) + w
    assert abs(sum(forces.values()) - H) < 1e-6
    fixed = ids[z[ids] < 790]
    free = ((u > 14) & (dist.min(1) > 9))[conn].all(1)

    def listing(a):
        return "".join(
            ",".join(map(str, a[i : i + 12])) + "\n" for i in range(0, len(a), 12)
        )

    inp = "*NODE\n" + "".join("%d,%.8f,%.8f,%.8f\n" % (i, *x[i]) for i in ids)
    inp += "*ELEMENT,TYPE=C3D10,ELSET=BODY\n" + "".join(
        str(i) + "," + ",".join(map(str, row)) + "\n" for i, row in zip(e, conn)
    )
    inp += (
        "*NSET,NSET=FIX\n"
        + listing(fixed)
        + "*NSET,NSET=LOAD\n"
        + listing(list(forces))
    )
    tail = "*STEP\n*STATIC\n*BOUNDARY\nFIX,1,3\n*CLOAD\n" + "".join(
        "%d,3,-%.10f\n" % (i, w) for i, w in forces.items()
    )
    tail += "*NODE PRINT,NSET=LOAD\nU\n*NODE PRINT,NSET=FIX\nRF\n*EL PRINT,ELSET=BODY\nS,ENER\n*END STEP\n"
    rows = []
    soft = np.zeros(len(e), bool)
    prev = None
    xy = np.c_[u, v][conn[:, :4]].mean(1)
    if beso:
        tree = cKDTree(xy)
        weights = tree.sparse_distance_matrix(tree, 4, output_type="coo_matrix")
        weights.data = 4 - weights.data
        weights = weights.tocsr()
    for it in range(beso + 1):
        mat = ""
        for mask, name, E in [(~soft, "FULL", 210000), (soft, "SOFT", 210)]:
            if not mask.any():
                continue
            mat += (
                "*ELSET,ELSET="
                + name
                + "\n"
                + listing(e[mask])
                + f"*MATERIAL,NAME={name}\n*ELASTIC\n{E}.,0.3\n*SOLID SECTION,ELSET={name},MATERIAL={name}\n"
            )
        (tmp / "part.inp").write_text(inp + mat + tail)
        r = subprocess.run(
            ["ccx", "part"], cwd=tmp, capture_output=True, text=True, timeout=200
        )
        if r.returncode or "Job finished" not in r.stdout:
            raise RuntimeError(r.stdout[-600:])
        rec = list(dat(tmp / "part.dat"))
        U, R, S, E = rec
        assert np.linalg.norm(R[:, 1:].sum(0) - [0, 0, H]) < 0.03
        mises = vm(S[:, 2:8])
        uz = -sum(forces[int(i)] * d for i, _, _, d in U) / H
        rows.append(
            dict(
                model=model,
                h=level,
                step=it,
                grams=mass,
                uz=uz,
                p99=np.percentile(mises, 99),
                peak=max(mises),
                removed=vol[soft].sum() / vol.sum(),
                elements=len(e),
            )
        )
        if field:
            assert np.array_equal(E[::4,0], e)
            np.savez(tmp/'boundary.npz',xy=xy,vol=vol,W=E[:,2].reshape(-1,4).mean(1))
        if it == beso:
            break
        assert np.array_equal(E[::4, 0], e)
        sen = E[:, 2].reshape(-1, 4).mean(1) * np.where(soft, 1000.0, 1.0)
        s = (weights @ (sen * vol)) / (weights @ vol)
        if prev is not None:
            s = 0.5 * (s + prev)
        prev = s
        order = np.argsort(np.where(free, s, np.inf))
        candidate = (
            np.cumsum(vol[order]) < min(0.15, 0.025 * (it + 1)) * vol[free].sum()
        )
        new = np.zeros_like(soft)
        new[order[candidate]] = True
        rows[-1]["restored"] = int(np.sum(soft & ~new))
        soft = new
    if beso:
        np.savez(tmp / "beso.npz", xy=xy, soft=soft)
    return rows


if __name__ == "__main__":
    for model in sys.argv[1:]:
        rows = []
        for level in [5.0, 4.0, 3.3, 2.5]:
            rows += isolate(model, 300, level, 8 if level == 4 else 0)
            pd.DataFrame(rows).to_csv(out / (model + "-local.csv"), index=False)
            print(rows[-1], flush=True)
