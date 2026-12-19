"""Additional one-factor D425 comparisons after A LC04."""
import json
import shutil
from src.d425_nl import CACHE, dest, solve


def main():
    a = json.loads((dest / 'A_LC04_info.json').read_text())
    for name, options in [('large', {'large': True}), ('soft', {'law': 'soft_N'}),
                          ('stiff', {'law': 'stiff_N'}), ('gap', {'gap': .005})]:
        folder = solve(CACHE / 'jobs' / a['job'], 'A', 'LC04_' + name,
                       prev=CACHE / 'd425' / a['hash'], **options)
        shutil.copyfile(folder / 'info.json', dest / f'A_LC04_{name}_info.json')


if __name__ == '__main__':
    main()
