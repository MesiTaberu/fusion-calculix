import json, nbformat, pytest
from src.deck import cfg, skin, patch, Path, np
from src.post import vm, pd
from src.study import frame
from src.beam import beam


def test_units():
    m = cfg("materials")
    assert np.isclose(m["Steel"]["rho"] * 1e9, 7.85)
    assert np.isclose(1e-3 * cfg("loads")["gravity"], 9.81)
    assert np.allclose(vm(np.eye(6)), [1, 1, 1, np.sqrt(3), np.sqrt(3), np.sqrt(3)])


def test_patch():
    x = np.array(
        [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0.5, 0, 0], [0.5, 0.5, 0], [0, 0.5, 0]]
    )
    w, A = patch(x, np.array([np.arange(6)]), {})
    assert A == 0.5 and np.allclose(w @ x, [1 / 3, 1 / 3, 0]) and np.isclose(w.sum(), 1)


def test_faces():
    t, p = skin(
        np.array([np.arange(10), [0, 2, 1, 10, 6, 5, 4, 11, 12, 13]]), np.array([0, 1])
    )
    assert len(t) == 6 and sum(p) == 3


def test_connection():
    a, s = frame(cfg("study")["base"])
    assert len(s) == 96 and 0 < a["deg"] < 0.1 and a["residual"] < 0.002
    assert len(set((r["x"], r["y"], r["z"]) for r in s)) == 96


@pytest.mark.parametrize("cant", [True, False])
def test_beams(cant):
    assert abs(beam(cant)["error_pct"]) < 3


def test_notebook():
    p = Path("notebooks/colab_analysis.ipynb")
    if not p.exists():
        pytest.skip("local notebook only")
    n = nbformat.read(p, 4)
    nbformat.validate(n)
    assert len(n.cells) == 34
    for cell in n.cells:
        if cell.cell_type == "code":
            compile(cell.source, "cell", "exec")


def test_cases():
    for level in ("coarse", "medium", "fine"):
        f = Path("results") / level / "minimal"
        if not (f / "summary.csv").exists():
            continue
        d = pd.read_csv(f / "balance.csv")
        assert d.frd_error.max() < 1e-5
        assert d[["Rx", "Ry", "Rz"]].abs().max().max() < 0.01
        assert d[["Mx", "My", "Mz"]].abs().max().max() < 0.1
        assert list(d.case[d.tip_margin < 0]) == ["LC05", "LC06", "LC07"]
        for c, info in json.loads((f / "loads.json").read_text()).items():
            if c > "LC02":
                assert abs(info["area"] / (2500 * np.pi) - 1) < 0.01


def test_active_set():
    for path in Path("results").glob("*/joint/*/active.csv"):
        assert pd.read_csv(path).violation.iloc[-1] < 1e-6
        assert len(pd.read_csv(path.parent / "fasteners.csv")) == 48
