import gmsh as g, numpy as np, pandas as pd, sys
from scripts.d425 import root
from src.jobs import CACHE


def assembly(folder):
    s = pd.read_csv(folder / "screen_1.csv").iloc[0]
    path = CACHE / "jobs" / s.job / "results/fine/joint/LC05/slots.csv"
    holes = pd.read_csv(path)
    assert len(holes) == 48
    g.initialize([])
    g.option.setNumber("General.Terminal", 0)
    o = g.model.occ
    try:
        parts = o.importShapes(str(folder / "cad/stand.step"))
        for r in holes.itertuples():
            b = np.array([r.x, r.y, r.z])
            a = np.array([r.nx, r.ny, r.nz])
            a /= np.linalg.norm(a)
            head = o.addCone(*(b + 6 * a), *(-2.5 * a), 5, 2.5)
            shank = o.addCylinder(*(b + 3.5 * a), *(-13.5 * a), 2.5)
            parts += o.fuse([(3, head)], [(3, shank)])[0]
            sleeve = o.addCylinder(*b, *(-13 * a), 3.9)
            hole = o.addCylinder(*(b + a), *(-15 * a), 2.5)
            parts += o.cut([(3, sleeve)], [(3, hole)])[0]
        o.synchronize()
        assert len(parts) == 108
        mass = sum(o.getMass(*k) for k in parts)
        dest = folder / "D425_M5.step"
        g.write(str(dest))
        g.clear()
        back = o.importShapes(str(dest))
        assert len(back) == 108
        joined = o.fragment(back[:1], back[1:])[0]
        vol = sum(o.getMass(*k) for k in joined if k[0] == 3)
        assert abs(vol - mass) < 0.01
        print("STEP", len(back), "delta mm3", vol - mass)
        holes[["label", "row", "x", "y", "z", "nx", "ny", "nz"]].to_csv(
            folder / "centers.csv", index=False
        )
    finally:
        g.finalize()


if __name__ == "__main__":
    assembly(root / sys.argv[1])
