from .visual import design, finalists, out, Path, pd
import shutil
import gmsh as g
import sys
from zipfile import ZipFile, ZIP_DEFLATED


def export(win):
    root = Path("trials", win)
    finalists(win)
    shutil.copyfile(
        next(Path(".femcache/data429").glob(win + "-*/fields.png")), out / "fields.png"
    )
    coords = []
    g.initialize()
    g.option.setNumber("General.Terminal", 0)
    o = g.model.occ
    for tier, s in design(win).items():
        for i, (x, y) in enumerate(s["xy"], 1):
            coords.append([tier, i, x, y, y + s["front"] - 450, -y - s["rear"]])
        g.clear()
        shapes = o.importShapes(str(root / "model.step"))

        def keep(t):
            x, y, z = o.getCenterOfMass(*t)
            return x < -120 and y < -300 and (z > 500) == (tier == "Upper")

        sel = list(filter(keep, shapes))
        assert len(sel) == 1, sel
        o.remove([t for t in shapes if t not in sel], recursive=True)
        o.synchronize()
        path = str(out / (tier + ".step"))
        g.write(path)
        g.clear()
        assert len(o.importShapes(path)) == 1
        o.synchronize()
        assert sum(
            g.model.getType(*t) == "Cone" for t in g.model.getEntities(2)
        ) == 2 * len(s["xy"])
    g.finalize()
    pd.DataFrame(
        coords,
        columns=["plate", "hole", "station_mm", "offset_mm", "Yfront_mm", "Yrear_mm"],
    ).to_csv(out / "holes.csv", index=False)
    with ZipFile(win + ".zip", "w", compression=ZIP_DEFLATED) as z:
        for f in [*root.iterdir(), *out.iterdir()]:
            if f.is_file() and f.suffix in (
                ".step",
                ".dxf",
                ".yaml",
                ".png",
                ".md",
                ".csv",
            ):
                z.write(f, f.name)


if __name__ == "__main__":
    export(sys.argv[1])
