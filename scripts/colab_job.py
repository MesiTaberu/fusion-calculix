"""Uploaded via colab exec to a fresh CPU runtime. No client authentication forwarded."""

import json, os, shutil, subprocess, sys, zipfile
from pathlib import Path


def run_fem():
    root = Path("/content/fem")
    with zipfile.ZipFile("/content/fem.zip") as z:
        z.extractall(root)
    args, sha = json.loads((root / "arguments.json").read_text())
    subprocess.run(["apt-get", "update", "-qq"], check=True)
    subprocess.run(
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
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"],
        check=True,
        cwd=root,
    )
    subprocess.run(
        [sys.executable, "-m", "src.matrix", *args],
        check=True,
        cwd=root,
        env=dict(
            os.environ,
            FEM_BACKEND="colab",
            GITHUB_SHA=sha,
            MPLBACKEND="Agg",
            PYVISTA_OFF_SCREEN="true",
        ),
    )
    shutil.make_archive("/content/report", "zip", root / "out")


run_fem()
