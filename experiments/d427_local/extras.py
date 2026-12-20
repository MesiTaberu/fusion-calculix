from pathlib import Path
import shutil,subprocess,sys
from local import deck,original
kind=sys.argv[1]
out=Path(kind)
deck(original()[0],out,5,kind)
if kind=='shape':
    script=Path('ccx-shape-HEAD/ccx-shape.py').read_text()
    edits={'path_calculix':'"ccx"','cpu_threads':'1','iterations_max':'3','max_node_shift':'0.08','file_name':'"part.inp"'}
    script='\n'.join(k+' = '+edits[k] if (k:=line.split(' = ')[0]) in edits else line for line in script.splitlines())
    script=script.replace("*INCLUDE,INPUT=","*EQUATION\\n*INCLUDE,INPUT=").replace("convergence_tolerance = 0.0001","convergence_tolerance = 0.000001")
    script=script.replace('    write_inp_h(file_i, file_h, boundary_shift)',"""
    eq=file_i+'.equ'
    rows=open(eq).readlines()
    eqpos=1
    while eqpos<len(rows) and rows[eqpos].strip()=='3':
        assert rows[eqpos+1].count(',')==9
        eqpos+=2
    assert all(line.count(',')==1 for line in rows[eqpos:])
    with open(eq,'w') as f:
        f.writelines(rows[:eqpos])
    write_inp_h(file_i, file_h, boundary_shift)""").replace('subprocess.call(', 'subprocess.check_call(')
    (out/'run.py').write_text(script)
    entry='run.py'
else:
    for f in Path('beso-HEAD').glob('*.py'):shutil.copy(f,out)
    with open(out/'beso_conf.py','a') as f:
        f.write('''
file_name="part.inp"
path_calculix="ccx"
for d in (domain_optimized,domain_density,domain_FI,domain_material,domain_same_state,domain_orientation,domain_thickness,domain_offset):
    d['TRIM']=d.pop('all_available')
domain_FI['TRIM']=[]
iterations_limit=6
cpu_cores=1
mass_goal_ratio=.90
save_resulting_format="csv vtk"
''')
    entry='beso_main.py'
subprocess.run([sys.executable,entry],cwd=out,check=True)
