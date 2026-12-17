import numpy as np, json
from pathlib import Path
from .post import vm
from .deck import skin


def grid(folder, case):
    import pyvista as pv

    D = np.load(
        folder / "split.npz"
        if (folder / "split.npz").exists()
        else folder.parent / "mesh.npz"
    )
    if (folder / "split.npz").exists():
        from .post import frd, dat

        if case != folder.name:
            raise ValueError("Select the case matching the joint folder")
        a = dict(np.load(folder / "solution.npz"))
        r = next(frd(folder / "main.frd", len(D["x"])))
        data = dat(folder / "main.dat")
        H = [next(data) for _ in range(4)][3]
        v = D["x"][D["e"][:, :4]]
        a.update(
            S=r["STRESS"],
            E=r["TOSTRAIN"],
            energy=np.linalg.det(v[:, 1:] - v[:, :1])
            / 6
            * H[:, 2].reshape(-1, 4).mean(1),
        )
    else:
        a = np.load(folder / (case + ".npz"))
    x, e, p, names = [D[k] for k in ("x", "e", "p", "names")]
    G = pv.UnstructuredGrid(
        np.c_[np.full(len(e), 10), e].ravel(), np.full(len(e), 24, np.uint8), x
    )
    G.cell_data["part"] = p
    G.field_data["names"] = names
    G.cell_data["IP_peak_VM"] = vm(a["ip"]).max(1)
    G.cell_data["energy_Nmm"] = a["energy"]
    G.point_data["U"] = a["u"]
    G.point_data["Umag"] = np.linalg.norm(a["u"], axis=1)
    for i, k in enumerate("XYZ"):
        G.point_data["U" + k] = a["u"][:, i]
    for key in ["S", "E"]:
        for j, k in enumerate(("XX", "YY", "ZZ", "XY", "YZ", "ZX")):
            G.point_data[key + k] = a[key][:, j]
    G.point_data["VM"] = vm(a["S"])
    for i, v in enumerate(
        np.linalg.eigvalsh(a["S"][:, [0, 3, 5, 3, 1, 4, 5, 4, 2]].reshape(-1, 3, 3)).T
    ):
        G.point_data["principal" + str(3 - i)] = v
    G.point_data["node_id"] = np.arange(len(x)) + 1
    G.cell_data["element_id"] = np.arange(len(e)) + 1
    return G


def cache(folder, case, G):
    from matplotlib import colormaps

    D = np.load(
        folder / "split.npz"
        if (folder / "split.npz").exists()
        else folder.parent / "mesh.npz"
    )
    t, p = skin(D["e"], D["p"])
    tri = t[:, [[0, 3, 5], [3, 1, 4], [5, 4, 2], [3, 4, 5]]].reshape(-1, 3)
    ids, inv = np.unique(tri.ravel(), return_inverse=True)
    raw = dict(
        ids=ids + 1,
        x=G.points[ids],
        u=G["U"][ids],
        tri=inv.reshape(-1, 3),
        parts=np.repeat(p, 4),
        names=D["names"],
        fields={},
        lut=colormaps["turbo"](np.linspace(0, 1, 256), bytes=True),
    )
    for key in [
        "Umag",
        "UX",
        "UY",
        "UZ",
        "VM",
        "principal1",
        "principal3",
        "SXX",
        "EXX",
    ]:
        raw["fields"][key] = G[key][ids]
    (folder / (case + ".surface.json")).write_text(
        json.dumps(raw, default=lambda x: x.tolist(), separators=(",", ":"))
    )


def view(
    folder="results/fine/minimal",
    case="LC04",
    field="Umag",
    scale=150,
    part=None,
    cut=False,
    edges=False,
    overlay=True,
    save=False,
    probe=None,
):
    import pyvista as pv

    folder = Path(folder)
    G = grid(folder, case)
    G.save(folder / (case + ".vtu"))
    cache(folder, case, G)
    if probe is not None:
        i = G.find_closest_point(probe)
        j = G.find_closest_cell(probe)
        print(
            "node",
            i + 1,
            G.points[i],
            G[field][i],
            "element",
            j + 1,
            G.field_data["names"][G["part"][j]],
        )
    if part:
        G = G.extract_cells(G["part"] == list(G.field_data["names"]).index(part))
    P = pv.Plotter(off_screen=save, window_size=(1500, 1200))
    P.set_background("#f6f7f9")
    if overlay:
        P.add_mesh(
            G.extract_surface(algorithm="dataset_surface").extract_feature_edges(
                feature_angle=28
            ),
            color="#64748b",
            opacity=0.32,
        )
    W = G.warp_by_vector("U", factor=scale)
    if cut:
        W = W.clip(normal="y", origin=(0, -225, 400))
    unit = (
        "mm"
        if field.startswith("U")
        else ("strain" if field.startswith("E") else "MPa")
    )
    P.add_mesh(
        W,
        scalars=field,
        cmap="turbo",
        show_edges=edges,
        lighting=False,
        scalar_bar_args=dict(
            title=field + "  [" + unit + "]",
            color="#192c43",
            vertical=True,
            position_x=0.82,
            position_y=0.22,
            height=0.55,
            width=0.09,
            fmt="%.4g",
        ),
    )
    P.add_text(
        f"{case}    /    {field}    /    x{scale:g}",
        position="upper_left",
        font_size=18,
        color="#192c43",
    )
    label = (
        "Joint springs" if (folder / "split.npz").exists() else "Bonded linear static"
    )
    P.add_text(
        f"Min {G[field].min():.5g}    Max {G[field].max():.5g} {unit}     |     {label}",
        position="lower_left",
        font_size=12,
        color="#192c43",
    )
    P.camera_position = [(1080, -2240, 1220), (0, -225, 425), (0, 0, 1)]
    P.enable_parallel_projection()
    P.camera.parallel_scale = 645
    if save:
        P.show(screenshot=str(folder / (case + "_" + field + ".png")))
    else:
        P.show()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    for name, val in dict(
        folder="results/fine/minimal", case="LC04", field="Umag", scale=150.0
    ).items():
        parser.add_argument("--" + name, default=val, type=type(val))
    parser.add_argument("--part")
    parser.add_argument("--probe", nargs=3, type=float)
    for k in ["cut", "edges", "save"]:
        parser.add_argument("--" + k, action="store_true")
    view(**vars(parser.parse_args()))
