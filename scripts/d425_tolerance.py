"""One-factor screening; preload means initial shortening equivalent, never torque."""
import json
from pathlib import Path
import pandas as pd
from src.d425_nl import CACHE, dest, solve

def screen():
    rows = []
    for case in ['LC05','LC04']:
        stem = 'A_' + case + ('_slack' if case=='LC05' else '')
        a = json.loads((dest/(stem+'_info.json')).read_text())
        rows.append(a)
        for name, pre, gap in [('low',50.,0.),('high',150.,0.),('clearance',100.,.01)]:
            folder = solve(CACHE/'jobs'/a['job'], 'A', case+'_'+name, case, pre,
                           'tension', CACHE/'d425'/a['hash'], gap=gap)
            rows.append(json.loads((folder/'info.json').read_text()))
            pd.DataFrame(rows).to_csv(dest/'tolerance.csv',index=False)

if __name__ == '__main__':
    screen()
