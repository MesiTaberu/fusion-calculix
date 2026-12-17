import os
import adsk.core as ac, adsk.fusion as af
import json, subprocess, traceback, time
from pathlib import Path

here = Path(__file__).resolve().parent
root = (
    Path((here / "root.txt").read_text(encoding="utf-8-sig").strip())
    if (here / "root.txt").exists()
    else here.parent
)
project = root
folder = root / "results/fine/minimal"
handlers = []
graphics = None
cached = None
panel = None
defs = []
process = None
menus = {
    "Pre": [
        "Material",
        "Mesh",
        "Boundary",
        "Load",
        "Connection",
        "Export STEP",
        "Export INP",
    ],
    "Solver": [
        "Generate Analysis",
        "Run Local",
        "Export Colab Package",
        "Import Results",
        "Solver Log",
    ],
    "Post": [
        "Contour",
        "Deformation",
        "Probe",
        "Animation",
        "Legend",
        "Load Case",
        "Component Visibility",
        "Maximum / Minimum",
        "Clear Results",
    ],
}
settings = {
    "Material": "materials",
    "Mesh": "mesh",
    "Boundary": "boundary",
    "Load": "loads",
    "Connection": "study",
}
state = dict(field="Umag", scale=150.0, part="All", case="LC04", detail="Full")


def app():
    return ac.Application.get()


def design():
    return af.Design.cast(app().activeProduct)


def select_project():
    global project, folder, cached
    d = design()
    if not d:
        return
    flat = root / "variants/flat"
    new = root
    if (
        d.rootComponent.allOccurrences.count == 12
        and (flat / "cad/parts.json").exists()
    ):
        names = {b.name for o in d.rootComponent.allOccurrences for b in o.bRepBodies}
        if set(json.loads((flat / "cad/parts.json").read_text())) == names:
            new = flat
    if project != new:
        project = new
        folder = new / ("results/fine/fixed" if new == flat else "results/fine/minimal")
        cached = None
        state.update(case="LC04", part="All")


def clear():
    global graphics
    if graphics and graphics.isValid:
        graphics.deleteMe()
    graphics = None


def data():
    global cached
    path = folder / (state["case"] + ".surface.json")
    key = (str(path), path.stat().st_mtime_ns)
    if not cached or cached[0] != key:
        cached = (key, json.loads(path.read_text()))
    return cached[1]


def draw(scale=None):
    global graphics
    d = data()
    v = d["fields"][state["field"]]
    a, b = min(v), max(v)
    if scale is None:
        scale = state["scale"]
    group = design().rootComponent
    box = group.preciseBoundingBox
    for j in range(3):
        if (
            max(
                abs(min(x[j] for x in d["x"]) - 10 * box.minPoint.asArray()[j]),
                abs(max(x[j] for x in d["x"]) - 10 * box.maxPoint.asArray()[j]),
            )
            > 1
        ):
            raise ValueError("CAD bounds mismatch. Check mm, origin and active design.")
    xyz = [(x + u * scale) * 0.1 for X, U in zip(d["x"], d["u"]) for x, u in zip(X, U)]
    colors = [c for z in v for c in d["lut"][round(255 * (z - a) / (b - a or 1))]]
    coords = af.CustomGraphicsCoordinates.create(xyz)
    coords.colors = colors
    tri = []
    for i, t in enumerate(d["tri"]):
        if state["part"] != "All" and d["names"][d["parts"][i]] != state["part"]:
            continue
        if state["detail"] == "Light":
            if i % 4:
                continue
            t = [t[0], d["tri"][i + 1][1], d["tri"][i + 2][2]]
        tri.extend(t)
    if not tri:
        raise ValueError("No exterior triangles")
    clear()
    graphics = group.customGraphicsGroups.add()
    mesh = graphics.addMesh(coords, tri, [], [])
    mesh.color = af.CustomGraphicsVertexColorEffect.create()
    mesh.isSelectable = False
    app().activeViewport.refresh()
    return (
        coords.coordinateCount,
        len(tri) // 3,
        round(max(abs(q - w) for q, w in zip(coords.coordinates, xyz)), 7),
        list(coords.colors) == colors,
        a,
        b,
    )


def launch(action):
    global process
    if process and process.poll() is None:
        raise RuntimeError("Analysis busy")
    log = (project / "results").joinpath("run.log")
    with log.open("w") as f:
        process = subprocess.Popen(
            [
                str(root / ".venv/Scripts/python.exe"),
                "-u",
                "-m",
                "src.pipeline",
                action,
                "fine",
            ],
            cwd=project,
            env=dict(os.environ, PYTHONPATH=str(root)),
            stdout=f,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def show(s):
    app().userInterface.messageBox(str(s), "StandFEM")


def export():
    d = design()
    dest = root / "cad" / ("export_" + str(time.time_ns()))
    dest.mkdir()
    em = d.exportManager
    assert em.execute(em.createSTEPExportOptions(str(dest / "stand.step")))
    parts = {}
    for b in list(d.rootComponent.bRepBodies) + [
        b for o in d.rootComponent.allOccurrences for b in o.bRepBodies
    ]:
        if b.name in parts:
            raise ValueError("Unique body names required")
        bb = b.preciseBoundingBox

        def mm(pt):
            return [10 * q for q in pt.asArray()]

        parts[b.name] = dict(
            min=mm(bb.minPoint),
            max=mm(bb.maxPoint),
            cog=mm(b.physicalProperties.centerOfMass),
            volume=b.volume * 1000,
        )
    (dest / "parts.json").write_text(json.dumps(parts, indent=2))
    show(str(dest) + "\nSet paths in config/geometry.yaml after checking parts.")


def action(name, inputs):
    global folder
    if name in settings:
        subprocess.Popen(
            ["notepad.exe", str(project / ("config/" + settings[name] + ".yaml"))]
        )
        return
    if name == "Export STEP":
        return export()
    if name == "Solver Log":
        return subprocess.Popen(["notepad.exe", str(project / "results/run.log")])
    if name in ["Run Local", "Generate Analysis", "Export INP", "Export Colab Package"]:
        return launch(
            {
                "Run Local": "all",
                "Generate Analysis": "mesh",
                "Export INP": "deck",
                "Export Colab Package": "package",
            }[name]
        )
    if name == "Import Results":
        dlg = app().userInterface.createFileDialog()
        dlg.filter = "Surface (*.surface.json)"
        if dlg.showOpen() == ac.DialogResults.DialogOK:
            f = Path(dlg.filename)
            folder = f.parent
            state["case"] = f.name.split(".")[0]
            state["part"] = "All"
            draw()
        return
    if name == "Clear Results":
        return clear()
    if name in [
        "Contour",
        "Deformation",
        "Component Visibility",
        "Load Case",
        "Animation",
    ]:
        for key in state:
            item = inputs.itemById(key)
            state[key] = float(item.value) if key == "scale" else item.selectedItem.name
        if name == "Animation":
            import adsk

            for i in range(7):
                draw(state["scale"] * i / 6)
                adsk.doEvents()
        else:
            draw()
        return
    d = data()
    v = d["fields"][state["field"]]
    if name == "Probe":
        j = d["ids"].index(int(inputs.itemById("nid").value))
        return show((d["x"][j], d["u"][j], v[j]))
    unit = (
        "mm"
        if state["field"].startswith("U")
        else ("strain" if state["field"].startswith("E") else "MPa")
    )
    show(
        f"{state['case']}  {state['field']} [{unit}]  x{state['scale']}\nBlue {min(v):.6g}  #{d['ids'][v.index(min(v))]}\nRed {max(v):.6g}  #{d['ids'][v.index(max(v))]}\nExterior, all parts"
    )


class Execute(ac.CommandEventHandler):
    def __init__(self, name):
        super().__init__()
        self.name = name

    def notify(self, args):
        try:
            action(self.name, args.command.commandInputs)
        except Exception:
            show(traceback.format_exc())


class Create(ac.CommandCreatedEventHandler):
    def __init__(self, name):
        super().__init__()
        self.name = name

    def notify(self, args):
        try:
            select_project()
            cmd = args.command
            ci = cmd.commandInputs
            if self.name in [
                "Contour",
                "Deformation",
                "Component Visibility",
                "Load Case",
                "Animation",
            ]:
                d = data()
                for k, vals in dict(
                    case=[p.name.split(".")[0] for p in folder.glob("*.surface.json")],
                    field=list(d["fields"]),
                    part=["All"] + d["names"],
                    detail=["Full", "Light"],
                ).items():
                    drop = ci.addDropDownCommandInput(
                        k, k, ac.DropDownStyles.TextListDropDownStyle
                    )
                    for v in sorted(vals):
                        drop.listItems.add(v, v == state[k])
                ci.addStringValueInput("scale", "Scale", str(state["scale"]))
            elif self.name == "Probe":
                ci.addStringValueInput("nid", "Surface node ID", str(data()["ids"][0]))
            h = Execute(self.name)
            handlers.append(h)
            cmd.execute.add(h)
        except Exception:
            show(traceback.format_exc())


def run(context):
    global panel
    select_project()
    ui = app().userInterface
    panels = ui.workspaces.itemById("FusionSolidEnvironment").toolbarPanels
    panel = panels.add("StandFemPanel", "StandFEM")
    for section, names in menus.items():
        sub = panel.controls.addDropDown(section, "", "StandFem" + section)
        for name in names:
            id = "StandFem" + name.replace(" ", "").replace("/", "")
            d = ui.commandDefinitions.addButtonDefinition(id, name, "StandFEM " + name)
            defs.append(d)
            h = Create(name)
            handlers.append(h)
            d.commandCreated.add(h)
            sub.controls.addCommand(d)


def stop(context):
    clear()
    if panel and panel.isValid:
        panel.deleteMe()
    for d in defs:
        if d.isValid:
            d.deleteMe()
    handlers.clear()
    defs.clear()
