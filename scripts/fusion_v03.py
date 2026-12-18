def run(context):
    import adsk.core as ac, adsk.fusion as af, json, os

    app = ac.Application.get()
    work = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "variants"
    )
    im = app.importManager
    doc = im.importToNewDocument(
        im.createFusionArchiveImportOptions(
            os.path.join(work, "flat/cad/OakStand_v02_NoFeet.f3d")
        )
    )
    doc.activate()
    d = af.Design.cast(app.activeProduct)
    root = d.rootComponent
    out = os.path.join(work, "v03/cad")
    assert root.allOccurrences.count == 12
    for key in ["CornerR", "OakThick", "PanelThick"]:
        d.userParameters.itemByName(key).expression = "30 mm"
    print(d.computeAll())
    errors = []
    for o in root.allOccurrences:
        for f in o.component.features:
            if f.healthState != af.FeatureHealthStates.HealthyFeatureHealthState:
                errors.append([f.name, f.errorOrWarningMessage])
    print(errors[:4])

    def mm(pt):
        return [round(a * 10, 6) for a in pt.asArray()]

    data = {}
    for o in root.allOccurrences:
        b = o.bRepBodies.item(0)
        bb = b.preciseBoundingBox
        data[b.name] = dict(
            min=mm(bb.minPoint),
            max=mm(bb.maxPoint),
            volume=b.volume * 1000,
            cog=mm(b.physicalProperties.centerOfMass),
            min_edge_mm=min(e.length * 10 for e in b.edges),
            min_face_mm2=min(f.area * 100 for f in b.faces),
        )
    for n in ("Oak", "SideR", "Bottom", "UpperRFront", "LowerRFront"):
        print(n, data[n]["min"], data[n]["max"])
    print(
        "Corners",
        *[10 * d.userParameters.itemByName(k).value for k in ("InnerTop", "ShelfTop")],
    )
    print(
        "min",
        min(v["min_edge_mm"] for v in data.values()),
        min(v["min_face_mm2"] for v in data.values()),
    )
    col = ac.ObjectCollection.create()
    for o in root.allOccurrences:
        col.add(o)
    request = d.createInterferenceInput(col)
    request.areCoincidentFacesIncluded = False
    count = d.analyzeInterference(request).count
    print("interference", count)
    assert not errors and count == 0 and len(data) == 12
    em = d.exportManager
    assert em.execute(em.createSTEPExportOptions(os.path.join(out, "stand.step")))
    assert em.execute(
        em.createFusionArchiveExportOptions(os.path.join(out, "OakStand_v03_30mm.f3d"))
    )
    with open(os.path.join(out, "parts.json"), "w") as f:
        json.dump(data, f, indent=2)
    print("saved")
