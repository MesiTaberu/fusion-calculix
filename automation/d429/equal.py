"""D430 net plate volume experiment."""

from .visual import design, Path
from automation.d428.cad import export, g, np, json
from scipy.optimize import brentq


def volume(p):
    g.initialize()
    g.option.setNumber("General.Terminal", 0)
    o = g.model.occ
    v = sorted(o.getMass(*s) for s in o.importShapes(str(p)))
    g.finalize()
    assert len(v) == 12 and v[8] > 5 * v[7]
    return sum(v[:8])


def predicted(d, t):
    total = 0
    for k, s in d.items():
        L, R, *_ = s["profile"]
        a = s["tip_radius"]
        b = s["ri"]
        h = np.radians(40 if k == "Upper" else 50)
        area = 2 * R * (L - b / np.tan(h)) - (2 - np.pi / 2) * a * a
        cut = np.pi * (3.3**2 * t + 2.7 * ((36 + 6 * 3.3 + 3.3**2) / 3 - 3.3**2))
        total += 4 * (
            2 * (area * t - len(s["xy"]) * cut)
            + 2 * R * (np.pi - 2 * h) * (b + t / 2) * t
        )
    return total


if __name__ == "__main__":
    ref = volume("trials/reference/model.step")
    print("D427E", ref, flush=True)
    for name in ["D430eq", "D430ctrl", "D430std"]:
        d = design("reference" if name == "D430ctrl" else "D429O")
        for k, s in d.items():
            s.pop("boundary", None)
            L, R, a = (106, 31, 24) if k == "Upper" else (80, 32, 21)
            s.update(profile=[L, R, 0, 0, 0], tip_radius=a)
        t = 4.5 if name == "D430std" else brentq(lambda t: predicted(d, t) - ref, 3, 6)
        for s in d.values():
            s["t"] = float(t)
        path = Path("trials", name)
        export(path, d)
        v = volume(path / "model.step")
        print(name, t, v, v / ref, flush=True)
        assert abs(v - predicted(d, t)) < 0.1

    # Same thickness, hole layout, root width, bend, installation and volume.
    d = design("reference")
    for s in d.values():
        s.update(profile=[80, 25, 0, 0, 0], tip_radius=20)
    length = 80 + (ref - predicted(d, 6)) / (16 * 50 * 6)
    for s in d.values():
        s["profile"][0] = float(length)
    path = Path("trials/D430iso")
    export(path, d)
    assert abs(volume(path / "model.step") - ref) < 0.1
