"""Offscreen VTK views and optional Fusion fields for a vertical joint job."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyvista as pv
from .vv_fields import extract

BG = "#f5f7fa"
INK = "#152c43"


def histogram(q, title, dest, x):
    fig, axes = plt.subplots(5, 2, figsize=(8, 10), layout="constrained", facecolor=BG)
    for ax, (k, v) in zip(axes.ravel(), q.items()):
        ax.hist(v, 32, color="#167b85")
        ax.set_title(f"{k}   {min(v):.3g} ... {max(v):.3g}", fontsize=11)
    fig.suptitle(title + "\nCounts | lengths mm, angles deg, volumes mm3", fontsize=12)
    fig.savefig(dest / "histogram.png")
    plt.close(fig)
    bad = q["SICN"] < 0.3
    pd.DataFrame(
        dict(
            element=np.where(bad)[0] + 1,
            SICN=q["SICN"][bad],
            **dict(zip("xyz", x[bad].T)),
        )
    ).to_csv(dest / "low_quality.csv", index=False)


def fusion_export(folder, G, dest, q, cp):
    # Preserve src.view.cache schema and avoid averaging over material interfaces.
    from .view import cache

    cache(folder, folder.name, G)
    source = folder / (folder.name + ".surface.json")
    d = json.loads(source.read_text())
    ids = np.array(d["ids"]) - 1
    nodal = G.cell_data_to_point_data()
    for k in ("EnergyDensity", "SICN"):
        d["fields"][k] = nodal[k][ids].tolist()
    for key, vals in [("Pressure", cp.pressure), ("Opening", cp.gap.clip(lower=0))]:
        values = np.zeros(G.n_points)
        for side in ("I", "J"):
            np.maximum.at(values, cp[side].values, vals.values)
        d["fields"][key] = values[ids].tolist()
    dest.mkdir(parents=True, exist_ok=True)
    import shutil
    from .jobs import variant

    job = folder.parents[3]
    sig = json.loads((job / "input.json").read_text())
    model = "v03_6100" if sig["settings"]["geometry"]["plate"]["L"] == 100 else "v03"
    (dest / "metadata.json").write_text(
        json.dumps(
            dict(
                variant=model,
                material="orthotropic",
                mesh=folder.parents[1].name,
                connection="joint",
                case=folder.name,
                job=job.name,
                step_sha256=sig["shape"]["step"],
                units="mm",
                origin=[0, 0, 0],
                study_id="J1" if (folder / "weights.json").exists() else "J0",
            )
        )
    )
    shutil.copy(variant(model) / "cad/parts.json", dest / "component_map.json")
    (dest / source.name).write_text(json.dumps(d, separators=(",", ":")))


def render(job, dest, case="LC04", mesh="fine", sha="36f48f7", fusion=None):
    job, dest = Path(job), Path(dest)
    folder = job / "results" / mesh / "joint" / case
    q, fields, locations, info = extract(folder, dest)
    settings = json.loads((job / "input.json").read_text())["settings"]
    load = settings["loads"]["cases"][case]
    plate = settings["geometry"]["plate"]
    title = f"{dest.name}   /   {case}   /   {mesh}   /   t{plate['t']:g} x {plate['b']} x {plate['L']}   /   base {sha}"
    subtitle = f"Fz {load['F'][2]:g} N   xy {load.get('xy','-')}   + gravity    |    job {job.name[:10]}"
    m = np.load(folder / "split.npz")
    sol = np.load(folder / f"{case}.npz")
    x, e, p, names = (m[k] for k in ("x", "e", "p", "names"))
    mid = x[e[:, :4]].mean(1)
    histogram(q, title, dest, mid)
    G = pv.UnstructuredGrid(
        np.c_[np.full(len(e), 10), e].ravel(), np.full(len(e), 24, np.uint8), x
    )
    u = sol["u"]
    G.point_data["UZ"] = u[:, 2]
    G.point_data["Umag"] = np.linalg.norm(u, axis=1)
    G.cell_data["SICN"] = q["SICN"]
    G.cell_data["EnergyDensity"] = sol["energy"] / q["vol"]
    for k, v in fields.items():
        G.cell_data[k] = v.min(1) if k == "principal3" else v.max(1)
    cp = pd.read_csv(folder / "contact.csv")
    if fusion:
        from .view import grid

        full = grid(folder, case)
        for k in ["SICN", "EnergyDensity"]:
            full.cell_data[k] = G[k]
        fusion_export(folder, full, Path(fusion), q, cp)
    steel = G.extract_cells(p >= 4)
    wood = G.extract_cells(p < 4)
    scene = pv.Plotter(off_screen=True, window_size=(800, 780))
    scene.set_background(BG)
    scales = {}

    def draw(
        name,
        obj,
        key,
        label,
        unit,
        limits,
        *,
        edges=False,
        cloud=0,
        zoom=False,
        section=False,
        overlay=False,
        loc=None,
    ):
        scene.clear()
        if cloud or overlay:
            scene.add_mesh(
                G.extract_surface(algorithm="dataset_surface").extract_feature_edges(
                    feature_angle=40
                ),
                color="#7c8998",
                line_width=1.4,
            )
        data = obj[key]
        if loc is None:
            loc = obj.points if key in obj.point_data else obj.cell_centers().points
        lo, hi = np.argmin(data), np.argmax(data)
        cmap = "RdBu_r" if limits[0] < 0 < limits[1] else "viridis"
        if key == "UZ":
            cmap = "viridis_r"
        scene.add_mesh(
            obj,
            scalars=key,
            show_scalar_bar=False,
            lighting=False,
            cmap=cmap,
            clim=limits,
            show_edges=edges,
            edge_color="#222831",
            style="points" if cloud else "surface",
            point_size=float(cloud or 5),
            render_points_as_spheres=bool(cloud),
        )
        scene.add_axes(viewport=(0, 0, 0.18, 0.18))
        center = (
            np.array([-279.0, -360.0, 780.0])
            if zoom
            else np.array([0.0, -225.0, 500.0])
        )
        direction = (
            np.array([0.0, -1.0, 0.0]) if section else np.array([0.49, -1.0, 0.37])
        )
        scene.camera_position = [center + direction * 1900, center, [0.0, 0.0, 1.0]]
        scene.enable_parallel_projection()
        scene.camera.parallel_scale = 84 if zoom else 510
        scene.reset_camera_clipping_range()
        image = scene.screenshot(return_img=True)
        fig = plt.figure(figsize=(8, 10.3), facecolor=BG)
        ax = fig.add_axes([0, 0.128, 1, 0.752])
        ax.imshow(image)
        ax.axis("off")

        def text(y, s, size, bold=False):
            fig.text(
                0.052,
                y,
                s,
                color=INK,
                fontsize=size,
                weight="bold" if bold else "normal",
            )

        text(0.963, title, 14, True)
        text(0.93, subtitle, 12)
        text(
            0.886,
            label + "  [" + unit + "]    " + ("x150" if overlay else "x1"),
            18,
            True,
        )
        bar = fig.add_axes([0.07, 0.12, 0.86, 0.022])
        fig.colorbar(
            matplotlib.cm.ScalarMappable(
                norm=matplotlib.colors.Normalize(*limits), cmap=cmap
            ),
            cax=bar,
            orientation="horizontal",
            ticks=np.linspace(*limits, 5),
        )
        bar.tick_params(labelsize=12)
        for i, y, kind in [(lo, 0.05, "MIN"), (hi, 0.018, "MAX")]:
            text(
                y,
                f"{kind}   {data[i]:.5g}    |    xyz (mm)   "
                + ",   ".join(f"{t:.2f}" for t in loc[i]),
                13,
            )
        fig.savefig(dest / (name + ".png"))
        plt.close(fig)
        scales[name] = dict(
            range=limits, min=float(data[lo]), max=float(data[hi]), unit=unit
        )

    draw("displacement", G, "UZ", "Vertical displacement", "mm", (-0.8, 0))
    deform = G.copy()
    deform.points = x + 150 * u
    draw(
        "overlay",
        deform,
        "Umag",
        "Displacement vs undeformed",
        "mm",
        (0, 0.8),
        overlay=True,
        loc=x,
    )
    draw("quality", G, "SICN", "Mesh quality", "SICN", (0, 1), edges=True)
    draw("joint", G, "SICN", "Upper left front", "SICN", (0, 1), edges=True, zoom=True)
    draw(
        "section",
        G.slice(normal="y", origin=[0, -360, 500]),
        "SICN",
        "Section at Y = -360 mm",
        "SICN",
        (0, 1),
        edges=True,
        zoom=True,
        section=True,
    )
    draw("energy", G, "EnergyDensity", "Strain energy density", "N mm/mm3", (0, 0.0002))
    for key, part, subset, label, limits in [
        ("VM", steel, p >= 4, "Steel / IP von Mises", (0, 15)),
        ("principal1", wood, p < 4, "Wood / max principal IP", (-1, 3)),
        ("principal3", wood, p < 4, "Wood / min principal IP", (-3, 1)),
    ]:
        ids = np.where(subset)[0]
        idx = (
            np.argmin(fields[key][ids], axis=1)
            if key == "principal3"
            else np.argmax(fields[key][ids], axis=1)
        )
        draw(key, part, key, label, "MPa", limits, loc=locations[ids, idx])
    points = pv.PolyData(x[cp.I])
    for key, y, label, unit, limit in [
        ("pressure", cp.pressure, "Contact pressure", "MPa", 0.5),
        ("opening", cp.gap.clip(lower=0), "Opening", "mm", 0.08),
        ("area", cp.area * (cp.pressure > 0), "Closed tributary area", "mm2", 150),
    ]:
        points[key] = y.values
        draw(key, points, key, label, unit, (0, limit), cloud=8)
    slots = (
        pd.read_csv(folder / "slots.csv")
        .groupby(["label", "row"])[["x", "y", "z"]]
        .mean()
        .reset_index()
    )
    bolts = pd.read_csv(folder / "fasteners.csv").merge(
        slots, on=["label", "row"], validate="one_to_one"
    )
    points = pv.PolyData(bolts[["x", "y", "z"]].values)
    for key, label, limit in [
        ("axial", "Screw withdrawal", 80),
        ("shear", "Screw shear", 40),
    ]:
        points[key] = bolts[key].clip(lower=0).values
        draw(key, points, key, label, "N", (0, limit), cloud=17)
    scene.close()
    (dest / "scales.json").write_text(
        json.dumps(dict(title=title, job=job.name, case=load, images=scales), indent=2)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--case", default="LC04")
    parser.add_argument("--mesh", default="fine")
    parser.add_argument("--sha", required=True)
    parser.add_argument("--fusion", type=Path)
    render(**vars(parser.parse_args()))
