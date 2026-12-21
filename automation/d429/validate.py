"""Independent STEP edge check in the upper and lower fitting planes."""

from .search import out, poles, bs, np, pd, Path, yaml
from automation.d428.doe import margin
import gmsh as g


def run():
    rows = []
    for d in sorted(Path("trials").glob("D429*")):
        spec = yaml.safe_load((d / "conditions.yaml").read_text())["design"]
        g.initialize()
        g.option.setNumber("General.Terminal", 0)
        o = g.model.occ
        v = o.importShapes(str(d / "model.step"))
        o.synchronize()
        assert len(v) == 12
        for name, s in spec.items():
            z = 820 if name == "Upper" else 180
            x0 = -320 if z == 820 else -207.150732346582
            y0 = s["front"] - 450
            (solid,) = [
                e
                for e in v
                if o.getCenterOfMass(*e)[0] < -120
                and o.getCenterOfMass(*e)[1] < -300
                and abs(o.getCenterOfMass(*e)[2] - z) < 70
            ]
            curves = set(
                k
                for face in g.model.getBoundary([solid], oriented=False)
                for k in g.model.getBoundary([face], oriented=False)
            )
            curves = [
                k
                for k in curves
                if g.model.getType(*k) == "BSpline" and o.getMass(*k) > 40
            ]
            t = np.linspace(0, 1, 5001)
            q = np.stack(poles(s), axis=1)
            xy = bs(t) @ q
            a, b = (bs(t, i) @ q for i in (1, 2))
            curvature = (
                np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
                / np.linalg.norm(a, axis=1) ** 3
            )
            targets = [(x + x0, y + y0, z) for x, y in xy[::100]]

            def error(e):
                p, r = g.model.getClosestPoint(*e, np.ravel(targets))
                return np.linalg.norm(np.reshape(p, (-1, 3)) - targets, axis=1).max()

            dev = min(map(error, curves))
            assert dev < 0.002, (d, dev)
            holes = np.abs(s["xy"])
            pitch = min(
                np.linalg.norm(np.array(p) - u)
                for p in s["xy"]
                for u in s["xy"]
                if p != u
            )
            ligament = np.linalg.norm(xy[:, None] - holes, axis=2).min() - 6
            assert pitch >= 20 and ligament >= 4 and margin(s) > 0
            rows.append(
                dict(
                    id=d.name,
                    tier=name,
                    count=len(holes),
                    min_radius=1 / curvature.max(),
                    pitch=pitch,
                    CSK_ligament=ligament,
                    max_error_mm=dev,
                )
            )
        g.finalize()
    pd.DataFrame(rows).to_csv(out / "inspection.csv", index=False)
    print(pd.DataFrame(rows).describe())


if __name__ == "__main__":
    run()
