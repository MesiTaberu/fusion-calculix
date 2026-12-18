"""StandFEM study selection and Fusion export."""

import argparse, itertools, json, os, shutil, time
from pathlib import Path
from .jobs import prepare, compute, sha, variant
from .metrics import extract
from .report import publish
from .view import cache, grid

DEFAULT = [f"LC{i:02}" for i in range(1, 8)]
FACTORS = dict(
    E=[0.7, 1.3], screw=[0.5, 2.0], contact=[10, 50, 100], gap=[0.2, 0.5], rt=[True]
)
LEVELS = ["coarse", "medium", "fine"]
MATS = ["isotropic", "orthotropic"]


def plan(a):
    full = a.study == "full"
    vs = (
        ["v02", "v03"]
        if a.variant == "all" or full or a.study == "thickness"
        else [a.variant]
    )
    ms = MATS if a.material == "both" or full or a.study == "material" else [a.material]
    cs = ["fixed", "joint"] if a.connection == "both" or full else [a.connection]
    ids = (
        DEFAULT
        if a.loadcases == "all"
        else list(dict.fromkeys(a.loadcases.upper().split(",")))
    )
    if not set(ids) <= set(DEFAULT + ["LC08", "LC09", "LC10", "LC11"]):
        raise ValueError(ids)
    for v, m in itertools.product(vs, ms):
        for l in LEVELS if a.study == "convergence" or full else [a.mesh]:
            yield v, l, m, ids, {}, cs
        if full or a.study == "sensitivity":
            if "joint" not in cs:
                yield v, a.mesh, m, ids, {}, ["joint"]
            for k, values in FACTORS.items():
                for val in values:
                    if k == "rt" and m == "isotropic":
                        continue
                    yield v, a.mesh, m, ids, {k: val}, ["joint"]


def collect(spec):
    v, l, m, ids, params, methods = spec
    base = prepare(v, l, m, ids, params)
    settings = json.loads((base / "input.json").read_text())["settings"]["geometry"][
        "material_model"
    ]
    for method in methods:
        for case in ids if method == "joint" else ids[:1]:
            hit = compute(base, l, method, case)
            folder = base / "results" / l / method
            if method == "joint":
                folder = folder / case
            for r in extract(base, l, v, folder):
                yield dict(
                    r,
                    variant=v,
                    mesh=l,
                    material=m,
                    connection=method,
                    study_id="-".join(f"{k}_{val}" for k, val in params.items())
                    or "base",
                    folder=str(folder),
                    job=base.name,
                    reused=hit,
                    oak=settings["oak"],
                    rubber=settings["rubber"],
                )


def export(rows, out, detail=False):
    copied = set()
    for r in rows:
        v, c = r["variant"], r["case"]
        folder = Path(r["folder"])
        meta = {
            k: r[k]
            for k in [
                "variant",
                "material",
                "connection",
                "mesh",
                "case",
                "study_id",
                "job",
                "oak",
                "rubber",
            ]
        }
        meta.update(
            step_sha256=sha(variant(v) / "cad/stand.step"),
            units="mm",
            origin=[0, 0, 0],
            commit=os.getenv("GITHUB_SHA", "local"),
        )
        name = "-".join(
            [
                v,
                r["material"],
                r["mesh"],
                r["connection"],
                r["study_id"],
                meta["commit"][:12],
            ]
        )
        dest = out / "fusion" / name / c
        dest.mkdir(parents=True, exist_ok=True)
        cache(folder, c, grid(folder, c))
        shutil.copy(folder / (c + ".surface.json"), dest)
        (dest / "metadata.json").write_text(json.dumps(meta, indent=2))
        shutil.copy(variant(v) / "cad/parts.json", dest / "component_map.json")
        if detail and folder not in copied:
            copied.add(folder)
            d = (
                out
                / "detail"
                / name
                / (c if r["connection"] == "joint" else "multistep")
            )
            d.mkdir(parents=True, exist_ok=True)
            for f in folder.iterdir():
                if f.suffix in [
                    ".inp",
                    ".frd",
                    ".dat",
                    ".sta",
                    ".cvg",
                    ".npz",
                    ".csv",
                    ".log",
                    ".json",
                ] and not f.name.endswith(".surface.json"):
                    shutil.copy(f, d)
            if r["connection"] == "fixed":
                shutil.copy(folder.parent / "mesh.npz", d)


def main():
    p = argparse.ArgumentParser()
    for key, choices in dict(
        variant=["v03", "v02","v03_6100", "all"],
        mesh=LEVELS,
        material=["orthotropic", "isotropic", "both", "transverse", "yaml"],
        connection=["fixed", "joint", "both"],
        study=[
            "standard",
            "material",
            "thickness",
            "convergence",
            "sensitivity",
            "full",
        ],
    ).items():
        p.add_argument("--" + key, choices=choices, default=choices[0])
    p.add_argument("--loadcases", default="all")
    p.add_argument("--detail", action="store_true")
    a = p.parse_args()
    start = time.monotonic()
    out = Path("out")
    if out.exists() and any(out.iterdir()):
        if not (out / "run_manifest.json").is_file():
            raise RuntimeError("Move previous unfinished out/ first")
        out.rename(Path(".femcache") / ("previous-" + str(time.time_ns())))
    rows = [r for spec in plan(a) for r in collect(spec)]
    export(rows, out, a.detail)
    publish(rows, out, start)


if __name__ == "__main__":
    main()
