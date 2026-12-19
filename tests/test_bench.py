import numpy as np
import pandas as pd
import pytest
from scripts.bench import template, convert


def test_measurements(tmp_path):
    template(tmp_path)
    with pytest.raises(ValueError):
        convert(tmp_path)
    d = pd.read_csv(tmp_path / "elastic.csv")
    d["load_N"] = d.step * 10
    d["net_response"] = np.where(
        d.group.isin(["Oak", "Rubber"]),
        d.load_N * 600**3 / (4 * 60 * 30**3 * 10000),
        d.load_N * 200 / 1e6,
    )
    d["u_load_N"] = 0.1
    d["u_response"] = 1e-5
    d.to_csv(tmp_path / "elastic.csv", index=False)
    g = pd.read_csv(tmp_path / "seats.csv")
    g["assembled_gap_mm"] = 0.05
    g.to_csv(tmp_path / "seats.csv", index=False)
    params = convert(tmp_path)
    assert np.isclose(params["wood_factor"]["Oak"], 10000 / 12150)
    assert len(params["seat_gaps"]) == 16
    estimates = pd.read_csv(tmp_path / "estimates.csv").set_index("group")
    assert np.isclose(estimates.loc["Upper80", "estimate"], 1e6)
    g.iloc[:-1].to_csv(tmp_path / "seats.csv", index=False)
    with pytest.raises(ValueError):
        convert(tmp_path)
