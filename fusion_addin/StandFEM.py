import os, importlib.util, webbrowser
import adsk.core as ac, adsk.fusion as af
import json, subprocess, traceback, time
from pathlib import Path

here = Path(__file__).resolve().parent
root = (
    Path((here / "root.txt").read_text(encoding="utf-8-sig").strip())
    if (here / "root.txt").exists()
    else here.parent
)
spec = importlib.util.spec_from_file_location("stand_ci", here / "ci_io.py")
ci_io = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_io)
records = {}
selected = None
reference = None
limits = None
project = root
folder = root / "results/fine/minimal"
handlers = []
graphics = None
cached = None
panel = None
defs = []
process = None
menus = {
    "Analysis": [
        "Export Analysis Package",
        "Open GitHub Actions",
        "Generate Local Analysis",
        "Import CI Results",
    ],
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
        "Select CI Result",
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


def active_parts():
    parts = {}
    d = design()
    if not d:
        return parts
    for o in [d.rootComponent, *d.rootComponent.allOccurrences]:
        for b in o.bRepBodies:
            bb = b.preciseBoundingBox

            def mm(pt):
                return [q * 10 for q in pt.asArray()]

            parts[(b.name if b.name not in parts else str(len(parts))+'#'+b.name)] = dict(
                min=mm(bb.minPoint),
                max=mm(bb.maxPoint),
                cog=mm(b.physicalProperties.centerOfMass),
                volume=b.volume * 1000,
            )
    if (root/'variants/d425/cad/parts.json').is_file():
        mapped=ci_io.map_d425(ci_io.inventory(root,'d425'),list(parts.values()),ci_io.json.loads((root/'variants/d425/assembly.json').read_text()))
        if mapped:
            return mapped
    return parts


def select_project():
    global project, folder, cached, selected, reference
    d = design()
    if not d:
        return
    new = root
    if d.rootComponent.allOccurrences.count or d.rootComponent.bRepBodies.count:
        parts = active_parts()
        for v in ["v02", "v03","v03_6100","d425"]:
            directory = ci_io.variant_path(root, v)
            if (directory / "cad/parts.json").exists() and ci_io.compatible(
                ci_io.inventory(root, v), parts
            ):
                new = directory
                break
    if project != new:
        project = new
        folder = new / ("results/fine/fixed" if new != root else "results/fine/minimal")
        cached = selected = reference = None
        state.update(case="LC04", part="All")


def choose(key, ref=None):
    global selected, reference, cached
    path, f, m = records[key]
    expected = ci_io.variant_path(root, m["variant"])
    if project != expected or not ci_io.compatible(
        ci_io.inventory(root, m["variant"]), active_parts()
    ):
        raise ValueError("Open matching " + m["variant"] + " F3D in Fusion first.")
    d = ci_io.load(root, records[key])
    if ref:
        if records[ref][2]["variant"] != m["variant"]:
            raise ValueError("Difference requires same CAD")
        d = ci_io.difference(d, ci_io.load(root, records[ref]))
    selected = key
    reference = ref
    cached = (("CI", key, ref), d)
    state.update(case=Path(f).name.split(".")[0], part="All")


def load_archive(path):
    global records
    records = ci_io.index(path)
    choices = [
        k
        for k, t in records.items()
        if project == ci_io.variant_path(root, t[2]["variant"])
    ]
    if not choices:
        raise ValueError(
            "No results matching the active CAD. Open the matching F3D, then Select CI Result."
        )
    key = next((k for k in choices if "LC04" in k), choices[0])
    choose(key)


def clear():
    global graphics
    if graphics and graphics.isValid:
        graphics.deleteMe()
    graphics = None


def data():
    global cached
    if selected:
        return cached[1]
    path = folder / (state["case"] + ".surface.json")
    key = (str(path), path.stat().st_mtime_ns)
    if not cached or cached[0] != key:
        cached = (key, json.loads(path.read_text()))
    return cached[1]


def draw(scale=None):
    global graphics
    d = data()
    v = d["fields"][state["field"]]
    a, b = limits or (min(v), max(v))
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
    colors = [
        c
        for z in v
        for c in d["lut"][max(0, min(255, round(255 * (z - a) / (b - a or 1))))]
    ]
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
    if project.name=="d425":
        if action!="matrix":
            raise ValueError("Use the D425 STEP and Import CI Results or Generate Local Analysis")
        (project/"results").mkdir(exist_ok=True)
        with (project/"results/run.log").open("w") as log:
            process=subprocess.Popen([str(root/".venv/Scripts/python.exe"),"-u","-m","scripts.d425_ci","A","LC04"],cwd=root,stdout=log,stderr=subprocess.STDOUT,creationflags=0x08000000)
        return
    (project / "results").mkdir(exist_ok=True)
    log = (project / "results").joinpath("run.log")
    with log.open("w") as f:
        process = subprocess.Popen(
            [str(root / ".venv/Scripts/python.exe"), "-u", "-m"]
            + (
                [
                    "scripts.fusion_job",
                    action,
                    "--variant",
                    project.name if project.name.startswith("v03") else "v02",
                    "--mesh",
                    "fine",
                    "--material",
                    "orthotropic",
                    "--connection",
                    "fixed",
                    "--loadcases",
                    "all",
                    "--study",
                    "standard",
                ]
                if action in ("export", "matrix")
                else ["src.pipeline", action, "fine"]
            ),
            cwd=root if action in ("export", "matrix") else project,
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

        parts[(b.name if b.name not in parts else str(len(parts))+'#'+b.name)] = dict(
            min=mm(bb.minPoint),
            max=mm(bb.maxPoint),
            cog=mm(b.physicalProperties.centerOfMass),
            volume=b.volume * 1000,
        )
    (dest / "parts.json").write_text(json.dumps(parts, indent=2))
    show(str(dest) + "\nSet paths in config/geometry.yaml after checking parts.")


def action(name, inputs):
    global folder, selected, reference, limits
    if name == "Open GitHub Actions":
        return webbrowser.open("https://github.com/MesiTaberu/fusion-calculix/actions")
    if name in ["Generate Local Analysis", "Export Analysis Package"]:
        if project == root:
            raise ValueError("Open a matching v02 or v03 CAD")
        return launch("matrix" if name == "Generate Local Analysis" else "export")
    if name == "Import CI Results":
        dlg = app().userInterface.createFileDialog()
        dlg.filter = "Fusion Artifact (*.zip)"
        if dlg.showOpen() == ac.DialogResults.DialogOK:
            load_archive(Path(dlg.filename))
            draw()
            show(selected)
        return
    if name == "Select CI Result" or (name == "Load Case" and selected):
        key = inputs.itemById("result").selectedItem.name
        ref = inputs.itemById("reference").selectedItem.name
        choose(key, ref if ref != "None" else None)
        draw()
        return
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
            selected = reference = None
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
        low, high = [inputs.itemById(k).value.strip() for k in ("low", "high")]
        limits = (float(low), float(high)) if low or high else None
        if limits and not limits[0] < limits[1]:
            limits = None
            raise ValueError("Set min < max")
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
        (
            str(selected)
            + " minus "
            + str(reference)
            + " range "
            + str(limits or "auto")
            + "\n"
            if selected
            else ""
        )
        + f"{state['case']}  {state['field']} [{unit}]  x{state['scale']}\nBlue {min(v):.6g}  #{d['ids'][v.index(min(v))]}\nRed {max(v):.6g}  #{d['ids'][v.index(max(v))]}\nExterior, all parts"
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
            if self.name == "Select CI Result" or (
                self.name == "Load Case" and selected
            ):
                if not records:
                    raise ValueError("Import CI Results first")
                for k, title, vals, picked in [
                    (
                        "result",
                        "CAD / Material / Joint / Mesh / Case",
                        sorted(records),
                        selected or sorted(records)[0],
                    ),
                    (
                        "reference",
                        "Subtract (same mesh)",
                        ["None"] + sorted(records),
                        reference or "None",
                    ),
                ]:
                    drop = ci.addDropDownCommandInput(
                        k, title, ac.DropDownStyles.TextListDropDownStyle
                    )
                    for v in vals:
                        drop.listItems.add(v, v == picked)
            elif self.name in [
                "Contour",
                "Deformation",
                "Component Visibility",
                "Load Case",
                "Animation",
            ]:
                d = data()
                for k, vals in dict(
                    case=[state["case"]]
                    if selected
                    else [p.name.split(".")[0] for p in folder.glob("*.surface.json")],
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
                for i, k in enumerate(("low", "high")):
                    ci.addStringValueInput(
                        k,
                        "Range " + k + " (blank auto)",
                        str(limits[i]) if limits else "",
                    )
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
