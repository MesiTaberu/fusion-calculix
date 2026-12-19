"""Isolate dependence of C3D4 native contact on sparse node numbers."""
import json
import shutil
import sys
from src.native425 import CACHE, run

def compact(source, out):
    out.mkdir(exist_ok=True)
    mapping = {}
    for path in source.glob('*.inp'):
        shutil.copyfile(path, out / path.name)
    for name in ['mesh','connections','loadcases']:
        file = out / (name+'.inp')
        rows = []
        for row in file.read_text().splitlines():
            if row.startswith('*'):
                section = row.split(',')[0]
            elif row.strip():
                cells = row.split(',')
                indices = []
                if section == '*NODE':
                    mapping[int(cells[0])] = len(mapping)+1
                    indices = [0]
                elif section in ('*NSET','*CLOAD'):
                    indices = [0]
                elif section == '*ELEMENT':
                    indices = range(1,len(cells))
                elif section == '*EQUATION' and len(cells)>1:
                    indices = range(0,len(cells),3)
                for i in indices:
                    if cells[i].strip():
                        cells[i] = str(mapping[int(cells[i])])
                row = ','.join(cells)
            rows.append(row)
        file.write_text('\n'.join(rows)+'\n')
    (out/'nodes.json').write_text(json.dumps(mapping))
    run(out)

if __name__ == '__main__':
    for method in sys.argv[1:]:
        base = CACHE/'native425'
        compact(base/method,base/(method+'dense'))
