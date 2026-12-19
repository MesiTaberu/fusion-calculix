"""No friction, no shank bearing. Necessary resultant bound, not a contact law."""
from src.d425_nl import CACHE, dest, solve
import json
import shutil

def main():
    a = json.loads((dest/'A_LC05_slack_info.json').read_text())
    f = solve(CACHE/'jobs'/a['job'], 'A', 'LC05_cap', 'LC05',
              law='tension', prev=CACHE/'d425'/a['hash'], seat=True)
    for name in ['info.json','fasteners.csv','history.csv']:
        shutil.copyfile(f/name,dest/('A_LC05_cap_'+name))

if __name__ == '__main__':
    main()
