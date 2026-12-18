import json, zipfile, sys, types, importlib.util
from pathlib import Path
import pytest
from fusion_addin import ci_io as io


def test_import_by_path(monkeypatch):
    adsk = types.ModuleType("adsk")
    adsk.core = types.SimpleNamespace(
        CommandEventHandler=object, CommandCreatedEventHandler=object
    )
    adsk.fusion = types.SimpleNamespace()
    for k, m in [
        ("adsk", adsk),
        ("adsk.core", adsk.core),
        ("adsk.fusion", adsk.fusion),
    ]:
        monkeypatch.setitem(sys.modules, k, m)
    path = Path("fusion_addin/StandFEM.py").resolve()
    spec = importlib.util.spec_from_file_location("stand_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert "Import CI Results" in mod.menus["Analysis"]


def test_ci_surface(tmp_path):
    root = Path(".")
    p = io.inventory(root, "v02")
    assert not io.compatible(p, io.inventory(root, "v03"))
    d = dict(
        names=list(p),
        x=[[-350, -450, 150], [350, 0, 850]],
        u=[[1, 0, 0], [0, 0, 0]],
        ids=[1, 2],
        parts=[],
        tri=[],
        fields={"UX": [1, 0]},
    )
    m = dict(
        variant="v02",
        units="mm",
        origin=[0, 0, 0],
        step_sha256=io.fingerprint(root, "v02"),
        material="isotropic",
        connection="fixed",
        mesh="fine",
    )
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("a/metadata.json", json.dumps(m))
        z.writestr("a/LC01.surface.json", json.dumps(d))
    item = next(iter(io.index(path).values()))
    assert io.load(root, item) == d
    assert io.difference(d, d)["fields"]["UX"] == [0, 0]
    for bad in [dict(units="cm"), dict(origin=[1, 0, 0]), dict(step_sha256="x")]:
        with pytest.raises(ValueError):
            io.validate(root, dict(m, **bad), d)
    with pytest.raises(ValueError):
        io.difference(d, dict(d, x=d["x"][::-1]))
