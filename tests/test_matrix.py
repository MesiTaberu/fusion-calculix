import json
import numpy as np
from src.jobs import variant, inputs, key, prepare
from src.matrix import DEFAULT
from src.metrics import extract
from src.jobs import compute


def test_signature_separates_material_and_shape():
    def sig(v, m):
        return inputs(v, "coarse", m, DEFAULT, {})[1]

    a, b, c = (
        sig("v02", "isotropic"),
        sig("v03", "isotropic"),
        sig("v03", "orthotropic"),
    )
    assert a["shape"] != b["shape"] == c["shape"]
    assert key(b) != key(c)
    assert key(c) != key(inputs("v03", "coarse", "orthotropic", ["LC04"], {})[1])


def test_variant_load_and_support():
    parts = json.loads((variant("v03") / "cad/parts.json").read_text())
    assert len(parts) == 12
    assert parts["Oak"]["max"] == [350, 0, 850]
    assert parts["Oak"]["min"] == [-350, -450, 820]
    assert parts["Bottom"]["min"][2] == 150
    assert parts["Bottom"]["max"][2] == 180
    base = prepare("v03", "coarse", "yaml", ["LC04", "LC11"], {})
    folder = base / "results/coarse/fixed"
    assert "FLOOR,1,3" in (folder / "boundary.inp").read_text()
    assert (folder / "materials.inp").read_text().count("ENGINEERING CONSTANTS") == 2
    compute(base, "coarse", "fixed", "LC04")
    assert compute(base, "coarse", "fixed", "LC04")
    rows = extract(base, "coarse", "v03", folder)
    assert np.allclose([r["fz"] for r in rows], [-1000, -900])
    assert all(
        r["force_error"] < 0.01
        and r["moment_error"] < 1
        and r["center_error"] < 1
        and r["floor_error"] == 0
        for r in rows
    )
