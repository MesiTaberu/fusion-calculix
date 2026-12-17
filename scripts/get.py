import os, requests, zipfile, io, tarfile, zstandard, hashlib
from pathlib import Path
import json, shutil

lock = json.loads(Path("scripts/windows-packages.json").read_text())
Path("tools").mkdir(exist_ok=True)
os.chdir("tools")
for pkg in [
    "calculix",
    "arpack",
    "libgfortran5",
    "libgcc",
    "libgomp",
    "libwinpthread",
    "libopenblas",
    "libblas",
    "liblapack",
]:
    if Path(pkg + ".done").exists():
        continue
    files = requests.get("https://api.anaconda.org/package/conda-forge/" + pkg).json()[
        "files"
    ]
    a = next(i for i in files if i["basename"] == lock[pkg])
    print(a["basename"], flush=True)
    data = requests.get(
        "https://conda.anaconda.org/conda-forge/" + a["basename"]
    ).content
    assert hashlib.sha256(data).hexdigest() == a["sha256"], data[:40]
    z = zipfile.ZipFile(io.BytesIO(data))
    with tarfile.open(
        fileobj=zstandard.ZstdDecompressor().stream_reader(
            z.open(next(k for k in z.namelist() if k.startswith("pkg-")))
        ),
        mode="r|",
    ) as t:
        for f in t:
            if f.name.lower().endswith((".dll", ".exe")):
                t.extract(f, "ccx", filter="data")
    Path(pkg + ".done").write_text(a["basename"])


shutil.copyfile(
    "ccx/Library/mingw-w64/bin/libarpack.dll", "ccx/Library/bin/libarpack.dll"
)
