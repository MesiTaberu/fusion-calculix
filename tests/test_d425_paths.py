"""Regression guards on the released validation data."""
import json

import numpy as np
import pandas as pd

from src.d425_nl import dest


def test_force_transfer():
    p = pd.read_csv(dest / 'paths.csv')
    sums = p.groupby(['tag','body']).sum(numeric_only=True)
    free = sums.drop(index='Bottom', level=1)
    assert len(free) == 44
    assert np.max(np.abs(free[['Fx','Fy','Fz']].values)) < .01
    assert np.max(np.abs(free[['Mx','My','Mz']].values)) < 5
    for tag, row in sums.xs('Bottom',level=1).iterrows():
        a = json.loads((dest/(tag+'_info.json')).read_text())
        load = 900 if a['case']=='LC11' else 1000
        assert abs(row.Fz + load + 9.81*a['mass_kg']) < .01


def test_cone_bound_and_reaction():
    cap = pd.read_csv(dest/'A_LC05_cap_fasteners.csv')
    assert len(cap)==48
    assert (cap.shear-cap.axial).max() < .01
    assert cap.slip_mm.max() < .25
    assert np.allclose(cap.kt*cap.slip_mm,cap.shear,atol=1e-7)
    a = json.loads((dest/'A_LC05_cap_info.json').read_text())
    assert abs(a['V']-cap.shear.max())<.01
    assert a['work_residual'] < 1e-6


def test_contact_steps():
    table = pd.read_csv(dest/'native.csv')
    assert {'mortarc4','penaltyc4','penalty3d'} <= set(table.model)
    for _,rows in table.groupby('model'):
        assert rows.step.tolist()==[1,2,3,4,5]
        assert rows.force_error_N.abs().max() < .01
        assert rows.center_z.iloc[3]<rows.center_z.iloc[2]
