"""Uploaded via colab exec to a fresh CPU runtime. No client authentication forwarded."""

import json, re, os, shutil, subprocess, sys, zipfile
from pathlib import Path


def run_fem():
    global stage
    stage = "extract"
    root = Path("/content/fem")
    with zipfile.ZipFile("/content/fem.zip") as z:
        z.extractall(root)
    args, sha = json.loads((root / "arguments.json").read_text())
    stage = "apt_update"
    run(["apt-get", "update", "-qq"])
    stage = "apt_install"
    run(
        [
            "apt-get",
            "install",
            "-y",
            "-qq",
            "calculix-ccx",
            "libglu1-mesa",
            "libgl1",
            "libegl1",
            "libxcursor1",
            "libxft2",
            "libxinerama1",
            "libxfixes3",
            "libxrender1",
            "libxext6",
            "libfontconfig1",
            "libgomp1",
        ],
    )
    stage = "pip"
    python = root / ".venv/bin/python"
    run([sys.executable, "-m", "pip", "install", "-q", "virtualenv"])
    run([sys.executable, "-m", "virtualenv", str(root / ".venv")])
    run([str(python), "-m", "pip", "install", "-q", "-r", "requirements.txt"], cwd=root)
    stage = "gmsh"
    clean = dict(PATH=os.environ["PATH"], HOME=str(root), LANG="C.UTF-8", OPENBLAS_NUM_THREADS="1")
    run([str(python), "-c", "import gmsh; gmsh.initialize([]); gmsh.finalize()"], env=clean)
    stage = "matrix"
    module = "src.matrix"
    if args[:1]==["--durability"]:
        module, args = "scripts.durability_ci", args[1:]
    run(
        [str(python), "-m", module, *args],
        cwd=root,
        env=dict(
            clean,
            FEM_BACKEND="colab",
            GITHUB_SHA=sha,
            MPLBACKEND="Agg",
            PYVISTA_OFF_SCREEN="true",
        ),
    )
    stage = "archive"
    shutil.make_archive("/content/report", "zip", root / "out")


def run(argv, **kwargs):
    result = subprocess.run(argv, capture_output=True, **kwargs)
    if result.returncode:
        # Only emit predetermined categories, never raw subprocess output.
        data = result.stderr + result.stdout
        frames = re.findall(rb'File "[^"]*/(matrix|mesh|jobs|deck|solve|report|figures|gmsh|view|post|metrics|wood|connect)\.py", line (\d{1,6})', data)
        if frames:
            print("FEM_FRAME_" + frames[-1][0].decode() + "_" + frames[-1][1].decode())
        for key in ("ModuleNotFoundError", "ImportError", "FileNotFoundError",
                    "RuntimeError", "TypeError", "AttributeError", "KeyError",
                    "ValueError", "PermissionError", "OSError", "AssertionError"):
            if key.encode() in data:
                print("FEM_KIND_" + key)
                break
        raise RuntimeError()


try:
    run_fem()
except Exception:
    print("FEM_ERROR_" + stage)
else:
    print("FEM_COMPLETE")
