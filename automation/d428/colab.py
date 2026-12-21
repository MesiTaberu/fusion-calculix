"""Send only the pinned, patched solver, STEP and conditions via the existing ADC CPU guard."""

import argparse, json, os, re, subprocess, tempfile, zipfile
from pathlib import Path
from scripts import dispatch

ENGINE = "ea887129ce456007af5edaf59225b005dccf0d0e"


def package(dest, args):
    (model,) = args
    if not re.fullmatch("[A-Za-z0-9_]+", model):
        raise ValueError("trial")
    src = Path(".femcache/engine")
    if (
        subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=src, text=True
        ).strip()
        != ENGINE
    ):
        raise ValueError("engine")
    subprocess.run(
        [
            "git",
            "apply",
            "--reverse",
            "--check",
            str(Path("automation/d428/engine.patch").resolve()),
        ],
        cwd=src,
        check=True,
    )
    with zipfile.ZipFile(dest, "w", 8) as z:
        for pattern in [
            "src/*.py",
            "variants/d426/config/*.yaml",
            "config/*.yaml",
            "docs/results/thread_vv/curve.csv",
            "requirements.txt",
        ]:
            for p in src.glob(pattern):
                rel = p.relative_to(src)
                if (
                    p.is_file()
                    and not p.is_symlink()
                    and rel.as_posix() != "src/matrix.py"
                ):
                    z.write(p, rel)
        z.write("automation/d428/run.py", "src/matrix.py")
        for f in ["conditions.yaml", "model.step"]:
            p = Path("trials", model, f)
            if (
                not p.resolve().is_relative_to(Path("trials").resolve())
                or p.is_symlink()
            ):
                raise ValueError("file")
            z.write(p)
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        z.writestr("arguments.json", json.dumps([["trials/" + model, "out"], sha]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trial")
    parser.add_argument("--offline", action="store_true")
    a = parser.parse_args()
    if a.offline:
        package(Path(".femcache/job.zip"), [a.trial])
    else:
        if Path("out").exists():
            raise FileExistsError("Run in a dedicated worktree without out/")
        dispatch.package = package
        with tempfile.TemporaryDirectory() as t:
            err = dispatch.colab(
                Path(t),
                [a.trial],
                os.environ.pop("COLAB_ADC_JSON", ""),
                bool(os.getenv("CI")),
            )
            if err:
                raise SystemExit(err)
