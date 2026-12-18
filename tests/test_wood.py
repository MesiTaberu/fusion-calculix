"""Single C3D10 tetra, exact consistent tractions from six independent 1 MPa stresses."""

import numpy as np
import pytest
from src.wood import apply, axes, compliance, library
from src.solve import run
from src.post import dat


def props(mode="orthotropic", **kw):
    m = {name: {} for name in ("Oak", "Rubber", "Steel")}
    geo = {
        "grain": {
            "Oak": [1, 0, 0],
            "Bottom": [1, 0, 0],
            "SideR": [0.173648, 0, 0.984808],
            "SideL": [-0.173648, 0, 0.984808],
        }
    }
    apply(m, geo, {"oak": mode, "rubber": mode, "steel": "isotropic"}, **kw)
    return m, geo


def test_library_and_axes():
    m, g = props()
    assert library()["Steel"]["yield"]["value"] == 245
    for k, x in g["axes"].items():
        q = axes(x[:3], x[3:])
        assert np.allclose(q @ q.T, np.eye(3))
        assert np.isclose(np.linalg.det(q), 1)
        assert np.allclose(props(swap=True)[1]["axes"][k][3:], q[2])
    for k in ("Oak", "Rubber"):
        e = m[k]["engineering"]
        s = compliance(e)
        assert np.allclose(s, s.T)
        assert np.linalg.eigvalsh(np.linalg.inv(s)).min() > 0
        for i, j, v in [(0, 1, e[3]), (0, 2, e[4]), (1, 2, e[5])]:
            reverse = -s[i, j] / s[j, j]
            assert np.isclose(v / e[i], reverse / e[j])
        t = props("transverse")[0][k]["engineering"]
        assert t[1] == t[2] and t[3] == t[4] and t[6] == t[7]
        assert np.isclose(t[8], t[1] / (2 * (1 + t[5])))
        assert "engineering" not in props("isotropic")[0][k]
        assert np.allclose(compliance(props(factor=0.7)[0][k]["engineering"]), s / 0.7)
    with pytest.raises(ValueError):
        axes([0, 1, 0])
    with pytest.raises(ValueError):
        compliance([-1] * 9)
    with pytest.raises(ValueError):
        props("bogus")


@pytest.mark.parametrize("wood,part", [("Oak", "Oak"), ("Rubber", "SideL")])
def test_single_ccx(tmp_path, wood, part):
    m, g = props()
    x = g["axes"][part]
    Q = axes(x[:3], x[3:])
    val = m[wood]["engineering"]
    s = compliance(val)
    pts = np.vstack((np.zeros(3), np.eye(3)))
    edges = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
    nodes = np.vstack([pts, [(pts[i] + pts[j]) / 2 for i, j in edges]])
    lines = ["*NODE,NSET=N"] + [
        str(i) + "," + ",".join(map(str, p)) for i, p in enumerate(nodes, 1)
    ]
    lines += [
        "*ELEMENT,TYPE=C3D10,ELSET=B",
        "1,1,2,3,4,5,6,7,8,9,10",
        "*MATERIAL,NAME=W",
        "*ELASTIC,TYPE=ENGINEERING CONSTANTS",
        ",".join(map(str, val[:8])),
        str(val[8]),
        "*ORIENTATION,NAME=G",
        ",".join(map(str, x)),
        "*SOLID SECTION,ELSET=B,MATERIAL=W,ORIENTATION=G",
        "*BOUNDARY",
        "1,1,3",
        "2,2,3",
        "3,3,3",
    ]
    grad = np.vstack([-np.ones(3), np.eye(3)])
    for i, j in [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]:
        stress = np.zeros((3, 3))
        stress[i, j] = stress[j, i] = 1
        global_stress = Q.T @ stress @ Q
        lines += ["*STEP", "*STATIC", "*CLOAD,OP=NEW"]
        for a, (b, c) in enumerate(edges, 5):
            for k, v in enumerate(global_stress @ (grad[b] + grad[c]) / 6, 1):
                lines.append(f"{a},{k},{v:.10e}")
        lines += ["*NODE PRINT,NSET=N", "U", "*NODE FILE", "U", "*END STEP"]
    (tmp_path / "main.inp").write_text("\n".join(lines) + "\n", encoding="ascii")
    run(tmp_path)
    measurements = []
    for disp in dat(tmp_path / "main.dat"):
        H = (disp[1:4, 1:] - disp[0, 1:]).T
        eps = Q @ ((H + H.T) * 0.5) @ Q.T
        measurements.append(
            [*np.diag(eps), 2 * eps[0, 1], 2 * eps[0, 2], 2 * eps[1, 2]]
        )
    np.testing.assert_allclose(np.array(measurements).T, s, rtol=3e-6, atol=1e-9)
