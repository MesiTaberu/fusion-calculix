"""Run after checkout of the pinned engine in .femcache/engine."""

from .results import design
from .doe import margin
from .run import inspect_step, conditions
from pathlib import Path
import pytest
import yaml
import numpy as np


@pytest.mark.parametrize(
    "model", sorted(p.name for p in Path("trials").iterdir() if p.is_dir())
)
def test_cad(model):
    path = Path("trials") / model
    s = design(model)
    cfg = conditions(path / "conditions.yaml")
    assert cfg["retained"] == [1, 0.3] and cfg["material"] == "orthotropic"
    for tier in s.values():
        assert margin(tier) >= 0
    parts, holes = inspect_step(path / "model.step", s)
    assert len(parts) == 12 and len(holes) == 8
    assert all(p["volume"] > 0 for p in parts.values())
    for name, g in holes.items():
        tier = s[name[:5]]
        expected = np.array(tier["xy"], float)
        if "Rear" in name and tier.get("mirror_rear"):
            expected[:, 1] *= -1
        assert np.allclose(np.c_[g["stations"], g["offsets"]], expected)


def test_reject_wrong_pattern():
    d = design("trim")
    d["Upper"]["xy"][0][0] += 0.5
    with pytest.raises(ValueError, match="Hole mismatch"):
        inspect_step(Path("trials/trim/model.step"), d)


def test_reject_horizontal(tmp_path):
    cfg = yaml.safe_load(Path("trials/trim/conditions.yaml").read_text())
    cfg["loads"] = ["LC06"]
    path = tmp_path / "conditions.yaml"
    path.write_text(yaml.safe_dump(cfg))
    with pytest.raises(ValueError, match="vertical"):
        conditions(path)


def test_interference():
    spec = design("trim")["Upper"]
    spec["xy"][1] = spec["xy"][0]
    assert margin(spec) < 0
