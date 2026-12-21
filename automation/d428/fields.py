from .results import metal
import numpy as np
from src.post import vm
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection


def draw(name, d, sub):
    m = np.load(d / "split.npz")
    p = m["p"]
    x = m["x"]
    e = m["e"][:, :4]
    z = np.load(d / "0.3/front1000/solution.npz")
    u = z["u"]
    ip = z["ip"]
    a = np.load(d / "0.3/base/solution.npz")["ip"]
    stress = vm(ip).max(1)
    j = p[np.where(p >= 4, stress, -1).argmax()]
    life = metal(a[p == j], ip[p == j])["life"].min(1)
    fig, axes = plt.subplots(3, 1, figsize=(6, 10), layout="constrained")
    fig.suptitle(name + "   |   30% clamp   /   front 1 kN   /   A")
    for ax, ids, val, label, lim in zip(
        axes,
        [p >= 0, p == j, p == j],
        [np.linalg.norm(u[e], axis=2).mean(1), stress[p == j], np.log10(life)],
        [
            "|U|  mm",
            m["names"][j] + "   Mises MPa",
            "log10 cycles   extrapolation only",
        ],
        [(0, 1.6), (0, 90), (6, 24)],
    ):
        tri = e[ids][:, [[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]].reshape(-1, 3)
        _, i, c = np.unique(np.sort(tri), axis=0, return_index=True, return_counts=True)
        idx = i[c == 1]
        points = x[tri[idx]]
        view = (
            np.array([0.38 if "R" not in str(m["names"][j]) else -0.38, -1, -0.51])
            if label.startswith("|U|")
            else np.array([0.9 if "R" not in str(m["names"][j]) else -0.9, -1, -0.78])
        )
        view /= np.linalg.norm(view)
        r = np.cross([0, 0, 1], view)
        r /= np.linalg.norm(r)
        order = np.argsort(points.mean(1) @ view)
        pc = PolyCollection(
            (points @ np.array([r, np.cross(view, r)]).T)[order],
            array=val[idx // 4][order],
            cmap="viridis",
            clim=lim,
            edgecolors="face",
            linewidths=0.25,
        )
        ax.add_collection(pc)
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(
            label
            + "   [%.2f, %.2f]" % (min(val), max(val))
            + ("   /   corner mean" if label.startswith("|U|") else ""),
            fontsize=10,
        )
        fig.colorbar(pc, ax=ax, shrink=0.78, extend="both")
    fig.savefig(sub / "fields.png", dpi=125)
    plt.close(fig)
