import base64, nbformat as nb
from pathlib import Path
from src.pipeline import package

package()
doc = nb.v4.new_notebook(
    metadata={
        "kernelspec": {
            "display_name": "Python 3",
            "name": "python3",
            "language": "python",
        }
    }
)


def step(label, code):
    doc.cells.extend(
        [
            nb.v4.new_markdown_cell("## %02d. " % (len(doc.cells) // 2 + 1) + label),
            nb.v4.new_code_cell(code),
        ]
    )


step(
    "環境構築・CPU ランタイム",
    """import subprocess,sys,os
def checked(*args):
    subprocess.run(args,check=True)
checked('apt-get','update','-qq')
checked('apt-get','install','-y','-qq','calculix-ccx','libglu1-mesa','libegl1','libgl1')
checked(sys.executable,'-m','pip','install','-q','gmsh>=4.15','pyvista>=0.49','meshio','numpy','scipy','pandas','matplotlib','psutil','pyyaml')""",
)
step(
    "依存関係確認",
    """import gmsh,pyvista as pv,numpy as np,pandas as pd,psutil,shutil
from pathlib import Path
print(sys.version,gmsh.__version__,pv.__version__,np.__version__,os.cpu_count(),psutil.virtual_memory().available)
assert shutil.which('ccx')
print(subprocess.run(['ccx','-v'],capture_output=True,text=True).stdout)""",
)
step(
    "Google Drive の利用は任意。次回復旧時も True にする",
    """use_drive=False
if use_drive:
    from google.colab import drive
    drive.mount('/content/drive')
backup=Path('/content/drive/MyDrive/StandFEM') if use_drive else None""",
)
step(
    "同梱の解析コードとSTEPを展開。外部ZIPでも差し替え可",
    """import base64,zipfile,io,json
work=Path('/content/StandFEM')
work.mkdir(exist_ok=True)
os.chdir(work)
if str(work) not in sys.path:sys.path.insert(0,str(work))
bundle=Path('/content/colab.zip')
with zipfile.ZipFile(bundle if bundle.exists() else io.BytesIO(base64.b64decode('"""
    + base64.b64encode(Path("colab.zip").read_bytes()).decode()
    + """'))) as z:z.extractall()
from src.mesh import cfg,generate
from src.pipeline import checkpoint
from src.deck import deck
from src.post import post
from src.view import view
from src.study import study
checked(sys.executable,'-m','src.beam')""",
)
step(
    "STEP読み込み",
    """gmsh.initialize([],interruptible=False)
try:
    gmsh.option.setNumber('General.Terminal',0)
    solids=gmsh.model.occ.importShapes(cfg('geometry')['step'])
    print(len(solids))
finally:gmsh.finalize()""",
)
step(
    "形状と部品の確認",
    """parts=json.loads(Path(cfg('geometry')['manifest']).read_text())
assert len(parts)==len(solids)
print(pd.DataFrame(parts).T)""",
)
step(
    "メッシュ生成",
    """level='coarse'
generate(level)""",
)
step(
    "品質確認",
    """mesh=np.load('results/'+level+'/mesh.npz')
print(mesh['x'].shape,mesh['e'].shape,np.percentile(mesh['quality'],[0,1,50]))""",
)
step(
    "解析条件設定。変更時はconfigを編集",
    """print(cfg('boundary'),cfg('loads'))
case='LC04'""",
)
step(
    "分割INP生成",
    """root=deck(level)
print(root)""",
)
step(
    "CalculiX実行・ケース別チェックポイント",
    """checkpoint(root,backup/level if backup else None)""",
)
step(
    "収束とログ確認",
    """print((root/'main.sta').read_text())
print([json.loads(p.read_text()) for p in root.glob('cases/*/done.json')])""",
)
step("結果読み込みと釣合い", """post(level)""")
step(
    "コンター表示",
    """from IPython.display import Image,display
view(root,case,save=True)
display(Image(filename=str(root/(case+'_Umag.png')),width=700))""",
)
step("接合部のパラメータスタディ", """study()""")
step(
    "結果比較",
    """print(pd.read_csv(root/'summary.csv'))
print(pd.read_csv('results/study.csv').groupby('var').uz.max())""",
)
step(
    "Google Drive保存・ローカルZIP出力",
    """dest=backup or work
dest.mkdir(exist_ok=True,parents=True)
archive=shutil.make_archive(str(dest/'stand-results'),'zip','results')
print(archive)
if not use_drive:
    from google.colab import files
    files.download(archive)""",
)
nb.validate(doc)
nb.write(doc, "notebooks/colab_analysis.ipynb")
