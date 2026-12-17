from pathlib import Path
import sys, json, shutil, zipfile


def package():
    with zipfile.ZipFile("colab.zip", "w", compression=8) as z:
        for pat in [
            "cad/stand.step",
            "cad/parts.json",
            "src/*.py",
            "config/*.yaml",
            "tests/*.py",
            "requirements.txt",
            "README.md",
            "scripts/setup.sh",
        ]:
            base = (
                Path(__file__).resolve().parents[1]
                if pat.startswith(("src/", "scripts/", "tests/", "requirements"))
                else Path(".")
            )
            for f in base.glob(pat):
                z.write(f, f.relative_to(base))


def checkpoint(root, backup=None):
    from .solve import run

    # Independent linear load cases. Concatenate only text reports for postprocessing.
    chunks = (root / "loadcases.inp").read_text().split("** ")[1:]
    assert len(chunks) == len(json.loads((root / "loads.json").read_text()))
    jobs = []
    for chunk in chunks:
        case = chunk.split()[0]
        job = root / "cases" / case
        job.mkdir(exist_ok=True, parents=True)
        if backup and (backup / case).exists() and not (job / "done.json").exists():
            shutil.copytree(backup / case, job, dirs_exist_ok=True)
        for f in root.glob("*.inp"):
            shutil.copyfile(f, job / f.name)
        (job / "loadcases.inp").write_text("** " + chunk)
        try:
            run(job)
        finally:
            if backup:
                shutil.copytree(job, backup / case, dirs_exist_ok=True)
        jobs.append(job)
        print(case, "ok", flush=True)
    for suffix in ("dat", "frd", "sta", "cvg"):
        with (root / ("main." + suffix)).open("wb") as out:
            for i, j in enumerate(jobs):
                f = j / ("main." + suffix)
                if not f.exists() and suffix == "cvg":
                    continue
                with f.open("rb") as inp:
                    if i and suffix in ("sta", "cvg"):
                        for _ in range(2 if suffix == "sta" else 4):
                            inp.readline()
                    shutil.copyfileobj(inp, out)
    (root / "done.json").unlink(missing_ok=True)


def process(action, level="fine"):
    if action == "package":
        return package()
    from .mesh import generate, cfg
    from .deck import deck
    from .solve import run
    from .post import post
    from .view import grid, cache, view

    if action in ("mesh", "all"):
        generate(level)
    if action == "mesh":
        return
    root = deck(level)
    if action == "deck":
        return
    if action == "cases":
        checkpoint(root)
    elif action == "all":
        run(root)
    else:
        raise ValueError(action)
    post(level)
    for c in cfg("loads")["cases"]:
        cache(root, c, grid(root, c))
    view(
        root,
        case="LC04"
        if "LC04" in cfg("loads")["cases"]
        else next(iter(cfg("loads")["cases"])),
        save=True,
    )


if __name__ == "__main__":
    process(*sys.argv[1:])
