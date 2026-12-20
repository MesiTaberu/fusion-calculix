"""Uploaded via colab exec to a fresh CPU runtime. No client authentication forwarded."""

import json, os, shutil, subprocess, sys, zipfile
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
        ],
    )
    stage = "pip"
    deps = root / "packages"
    run(
        [sys.executable, "-m", "pip", "install", "-q", "--target", str(deps), "-r", "requirements.txt"],
        cwd=root,
    )
    stage = "matrix"
    run(
        [sys.executable, "-m", "src.matrix", *args],
        cwd=root,
        env=dict(
            os.environ,
            PYTHONPATH=str(deps), OPENBLAS_NUM_THREADS="1",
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
