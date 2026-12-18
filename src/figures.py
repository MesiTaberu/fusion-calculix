"""Headless report graphics. No VTK display or external fonts required."""

from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import numpy as np
import pandas as pd
from .deck import skin
from .post import vm

INK = "#163249"
TEAL = "#008071"
GOLD = "#dc8132"
V = np.array([0.45, -1, 0.38])
V /= np.linalg.norm(V)
U = np.cross([0, 0, 1], V)
U /= np.linalg.norm(U)
CAM = np.array([U, np.cross(V, U), V]).T


def project(x):
    return (x - [0, -225, 500]) @ CAM


def _save(fig, path):
    fig.savefig(path, dpi=128, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, pad=10, color=INK, weight="bold")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", alpha=0.18)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK, labelsize=8)


def _read(row):
    folder = Path(row["folder"])
    split = row["connection"] == "joint"
    with np.load(folder / "split.npz" if split else folder.parent / "mesh.npz") as z:
        x, e, p, names = [z[k] for k in ("x", "e", "p", "names")]
    with np.load(
        folder / "solution.npz" if split else folder / (row["case"] + ".npz")
    ) as a:
        u = a["u"]
        stress = vm(a["ip"]).max(1)
    return x, e, p, names, u, stress


def surface(ax, x, e, p, names, kind, u, stress, limit, scale):
    steel = np.array([s.startswith(("Upper", "Lower")) for s in names])
    if kind == "steel":
        mask = steel[p]
        # Display peak IP value of each boundary tetrahedron, never nodal averages.
        t, i = skin(e[mask], np.where(mask)[0])
    else:
        t, i = skin(e, p)
    warped = kind in ("deformation", "displacement")
    xx = project(x + scale * u if warped else x)
    q = xx[t[:, :3]]
    idx = np.argsort(q[:, :, 2].mean(axis=1))
    t = t[idx]
    i = i[idx]
    cmap = plt.get_cmap("viridis")
    norm = Normalize(0, max(limit, 1e-9))
    verts = xx[t[:, :3], :2]
    if kind == "steel":
        colors = cmap(norm(stress[i]))
    elif warped:
        colors = cmap(norm(np.linalg.norm(u[t], axis=2).mean(axis=1)))
    else:
        colors = np.array(
            [
                GOLD if name == "Oak" else (INK if stiff else TEAL)
                for name, stiff in zip(names, steel)
            ]
        )[i]
    edges = INK if kind == "mesh" else "face"
    ax.add_collection(
        PolyCollection(
            verts,
            facecolors=colors,
            edgecolors=edges,
            linewidths=0.23,
            antialiased=False,
        )
    )
    if kind == "deformation":
        from scipy.spatial import ConvexHull

        for a in range(4):
            y = project(x[np.unique(e[p == a])])[:, :2]
            boundary = ConvexHull(y).vertices
            ax.plot(
                *y[np.r_[boundary, boundary[0]]].T, color="#e84a34", lw=1.1, ls="--"
            )
    if kind == "load":
        floor = np.array(
            [
                [a, b, 150]
                for a, b in [(-200, 0), (-200, -450), (200, -450), (200, 0), (-200, 0)]
            ]
        )
        floor = floor.astype(float)
        floor[:, 0] *= max(abs(x[np.isclose(x[:, 2], 150), 0])) / 200
        ax.plot(*project(floor)[:, :2].T, lw=3, color="#e04633", label="Fixed XYZ")
    ax.axis("off")
    ax.set_aspect("equal")
    ax.set(xlim=(-510, 510), ylim=(-530, 610))
    if warped or kind == "steel":
        ax.figure.colorbar(
            ScalarMappable(norm, cmap),
            ax=ax,
            shrink=0.64,
            pad=0.01,
            label="MPa" if kind == "steel" else "mm",
        )


def label(r):
    return "  /  ".join(
        r[k] for k in ("variant", "material", "connection", "case", "mesh")
    )


def render(rows, out):
    """Save representative paired contour maps and quantitative comparisons."""
    dest = Path(out) / "contour_images"
    dest.mkdir(exist_ok=True, parents=True)
    data = [r for r in rows if r.get("study_id", "base") == "base"] or list(rows)
    if not data:
        return
    order = {"coarse": 0, "medium": 1, "fine": 2}
    pref = lambda r: (
        r["case"] == "LC04",
        order[r["mesh"]],
        r["variant"] == "v03",
        r["material"] == "orthotropic",
        r["connection"] == "joint",
    )
    ref = max(data, key=pref)
    chosen = [r for r in data if r["case"] == ref["case"] and r["mesh"] == ref["mesh"]]
    umax = max(r["max_norm"] for r in chosen)
    smax = max(r["steel_ip_vm"] for r in chosen)
    scale = min(150, max(1, int(105 / max(umax, 1e-8))))
    for r in chosen:
        if not r.get("folder"):
            continue
        folder = Path(r["folder"])
        if not folder.exists():
            continue
        x, e, p, names, u, stress = _read(r)
        kinds = ["displacement", "steel"]
        if r is ref:
            kinds += ["geometry", "mesh", "load", "deformation"]
        for kind in kinds:
            fig, ax = plt.subplots(figsize=(5.1, 5.6))
            surface(
                ax,
                x,
                e,
                p,
                names,
                kind,
                u,
                stress,
                smax if kind == "steel" else umax,
                scale,
            )
            desc = dict(
                steel="Steel | peak element von Mises",
                mesh="C3D10 | corner edges",
                geometry="Oak / rubberwood / steel",
                load="Applied resultant and fixture",
                displacement=f"Displacement | x{scale}",
                deformation=f"Original outlines / deformed x{scale}",
            )[kind]
            if kind == "load":
                info = (
                    folder / "loads.json"
                    if r["connection"] == "fixed"
                    else folder.parents[1] / "fixed/loads.json"
                )
                if info.exists():
                    c = json.loads(info.read_text())[r["case"]]
                    f = np.array(c["F"])
                    pt = project(np.array(c["xyz"]))[:2]
                    if np.linalg.norm(f) > 0:
                        vec = (f @ CAM)[:2] / np.linalg.norm(f)
                        ax.annotate(
                            "",
                            xy=pt,
                            xytext=pt - 125 * vec,
                            arrowprops=dict(arrowstyle="-|>", color=INK, lw=2),
                        )
                    ax.text(
                        -490, 545, f"F = {np.round(f, 1)} N   + gravity", fontsize=9
                    )
                ax.legend(loc="lower left", frameon=False)
            ax.set_title(desc + "\n" + label(r), loc="left", color=INK, fontsize=10)
            suffix = (
                "_"
                + "_".join(r[k] for k in ("variant", "material", "connection", "case"))
                if kind in ["displacement", "steel"]
                else ""
            )
            _save(fig, dest / (kind + suffix + ".png"))
    bolts = [
        r
        for r in data
        if r["connection"] == "joint"
        and (Path(r.get("folder", "")) / "fasteners.csv").exists()
    ]
    if bolts:
        r = max(bolts, key=pref)
        s = pd.read_csv(Path(r["folder"]) / "fasteners.csv")
        fig, ax = plt.subplots(figsize=(9, 4.2))
        X = np.arange(len(s))
        ax.bar(X - 0.21, s.axial.clip(lower=0), 0.42, color=TEAL, label="Withdrawal")
        ax.bar(X + 0.21, s.shear, 0.42, color=GOLD, label="Shear")
        ax.set_xticks(X[1::3], s.label[1::3], rotation=48, ha="right")
        style(ax, "Screw loads [N]  |  " + label(r))
        ax.legend(frameon=False, ncols=2)
        ax.set_xlabel("Three stations per flange, from bend to tip")
        _save(fig, dest / "screws.png")
    d = pd.DataFrame(data)
    main = d[d.mesh == ref["mesh"]]
    for field, stem in [
        ("connection", "cases"),
        ("material", "material"),
        ("variant", "thickness"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 3.4))
        a = main.copy()
        for k in ["connection", "material", "variant"]:
            if k != field:
                a = a[a[k] == ref[k]]
        if field != "connection" and a[field].nunique() < 2:
            candidates = main[main.connection == "fixed"]
            if len(candidates):
                a = candidates[
                    candidates["variant" if field == "material" else "material"]
                    == ref["variant" if field == "material" else "material"]
                ]
        if not len(a):
            plt.close(fig)
            continue
        q = a.pivot_table(index="case", columns=field, values="max_norm", aggfunc="max")
        q.plot.bar(ax=ax, color=[TEAL, GOLD], rot=0, width=0.75)
        style(
            ax,
            "Peak displacement [mm]  |  "
            + " / ".join(
                a.iloc[0][k]
                for k in ["connection", "material", "variant", "mesh"]
                if k != field
            ),
        )
        ax.set_xlabel("")
        ax.legend(frameon=False, ncols=2)
        _save(fig, dest / (stem + ".png"))
    if d.mesh.nunique() > 1:
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), layout="constrained")
        for ax, k, title in zip(
            axes,
            ["max_norm", "steel_ip_vm", "pull_N"],
            ["Peak displacement [mm]", "Steel peak VM [MPa]", "Withdrawal [N]"],
        ):
            if k in d:
                sub = d[
                    (d.case == ref["case"])
                    & (d.variant == ref["variant"])
                    & (d.material == ref["material"])
                ]
                for spec, g in sub.groupby("connection"):
                    y = pd.to_numeric(g[k], errors="coerce")
                    if y.notna().any():
                        ax.plot(
                            g.mesh.map(order),
                            y,
                            "o-",
                            label=spec,
                            color=TEAL if spec == "fixed" else GOLD,
                        )
            style(ax, title)
            ax.set_xticks(range(3), list(order))
            if ax.lines:
                ax.legend(frameon=False)
            else:
                ax.text(0.5, 0.5, "Not evaluated", ha="center", transform=ax.transAxes)
        fig.suptitle(
            " / ".join(ref[k] for k in ("variant", "material", "case")), color=INK
        )
        _save(fig, dest / "convergence.png")

