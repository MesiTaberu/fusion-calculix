"""Run from project root. Sequential to limit peak RSS."""

import subprocess, sys
from pathlib import Path
from src.jobs import prepare, compute


def run(script, *args):
    subprocess.run([sys.executable, "-m", "scripts.d4_" + script, *args], check=True)


if __name__ == "__main__":
    Path("results/D4_VV").mkdir(exist_ok=True)
    run("control")
    jobs = []
    for tag, h, b, d, cases in [
        ("A", 24, 6, 2.5, ["LC04", "LC11", "LC05"]),
        ("B", 20, 4, 1.8, ["LC11", "LC04", "LC05"]),
        ("C", 20, 4, 1.2, ["LC11"]),
    ]:
        options = dict(
            distribution=dict(radius=4.5),
            mesh_override=dict(fine=h, steel_mm=b, hole_mm=d),
        )
        job = prepare("d4", "fine", "orthotropic", cases, options)
        for case in cases:
            compute(job, "fine", "joint", case)
        jobs.append(tag + "=" + job.name)
    run("check", *jobs)
    run("vv", *jobs)
    run("map")
    run("report")
