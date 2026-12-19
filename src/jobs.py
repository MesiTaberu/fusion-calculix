"""Content-addressed workspaces; one process per working directory."""

import contextlib, hashlib, json, os, shutil, time, sys, subprocess
from pathlib import Path
import yaml, gmsh
from .mesh import generate
from .deck import deck
from .solve import run
from .connect import build, iterate, read

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".femcache"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def variant(v):
    return (
        ROOT / "variants" / dict(v02="flat", v03="v03", v03_6100="v03_6100", d4="d4", d425="d425")[v]
    )


def solver():
    path = ROOT / "tools/ccx/Library/bin/ccx.exe"
    exe = str(path) if path.exists() else shutil.which("ccx")
    if not exe:
        raise RuntimeError("ccx not installed")
    r = subprocess.run([exe, "-v"], capture_output=True, text=True)
    return dict(version=(r.stdout + r.stderr).strip()[:100], binary=sha(exe))


def inputs(v, mesh, material, ids, params):
    src = variant(v)
    cfg = {
        p.stem: yaml.safe_load(p.read_text(encoding="utf8"))
        for p in sorted((src / "config").glob("*.yaml"))
    }
    g = cfg["geometry"]
    st = cfg["study"]
    g.update(
        step=str((src / "cad/stand.step").resolve()),
        manifest=str((src / "cad/parts.json").resolve()),
    )
    if material != "yaml":
        g["material_model"] = dict(oak=material, rubber=material, steel="isotropic")
    g.setdefault(
        "material_model", dict(oak="isotropic", rubber="isotropic", steel="isotropic")
    )
    g.update(modulus_factor=params.get("E", 1.0), swap_all=params.get("rt", False))
    for axis in ["axial", "shear"]:
        st["screw"][axis] *= params.get("screw", 1.0)
    if "contact" in params:
        st["screw"]["compression_N_mm3"] = params["contact"]
    st["gap_mm"] = params.get("gap", 0.0)
    st["seat_gaps"] = params.get("seat_gaps", {})
    if "wood_factor" in params:
        g["wood_factor"] = params["wood_factor"]
    allcases = {
        **cfg["loads"]["cases"],
        **yaml.safe_load((ROOT / "config/extra.yaml").read_text()),
    }
    cfg["loads"]["cases"] = {i: allcases[i] for i in ids}
    if "mesh_override" in params:
        cfg["mesh"].update(params["mesh_override"])
    if "distribution" in params:
        st["distribution"] = params["distribution"]
    if "regions" in params:
        cfg["loads"]["cases"].update(params["regions"])
    if params.get("nadir"):
        g["rubber_constants"] = yaml.safe_load(
            (ROOT / "config/rubber_nadir.yaml").read_text(encoding="utf8")
        )["engineering"]
    if params.get("consistent"):
        for load in cfg["loads"]["cases"].values():
            for a in load.get("parts", [load]):
                if "diameter" in a:
                    a["consistent"] = True
    shape = dict(
        step=sha(g["step"]),
        parts=sha(g["manifest"]),
        mesh=cfg["mesh"],
        level=mesh,
        groups=g["parts"],
        generator=sha(ROOT / "src/mesh.py"),
        gmsh=gmsh.__version__,
    )
    signature = dict(
        shape=shape,
        settings={
            **cfg,
            "geometry": {k: v for k, v in g.items() if k not in ("step", "manifest")},
        },
        library=sha(ROOT / "config/material_library.yaml"),
        solver=solver(),
        code={
            n: sha(ROOT / "src" / (n + ".py"))
            for n in [
                "jobs",
                "deck",
                "connect",
                "interfaces",
                "solve",
                "wood",
                "post",
                "distribution",
                "regions",
            ]
        },
    )
    return cfg, signature


@contextlib.contextmanager
def cwd(path):
    prev = Path.cwd()
    path.mkdir(exist_ok=True, parents=True)
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prev)


def prepare(v, mesh, material, ids, params):
    cfg, sig = inputs(v, mesh, material, ids, params)
    base = CACHE / "jobs" / key(sig)
    with cwd(base):
        Path("config").mkdir(exist_ok=True)
        for k, c in cfg.items():
            Path("config/" + k + ".yaml").write_text(
                yaml.safe_dump(c, sort_keys=False), encoding="utf8"
            )
        Path("input.json").write_text(json.dumps(sig, indent=2))
        level = Path("results") / mesh
        level.mkdir(exist_ok=True, parents=True)
        cached = CACHE / "meshes" / (key(sig["shape"]) + ".npz")
        cached.parent.mkdir(exist_ok=True, parents=True)
        if not cached.exists():
            generate(mesh)
            tmp = cached.with_suffix(f".{os.getpid()}.tmp")
            shutil.copyfile(level / "mesh.npz", tmp)
            tmp.replace(cached)
        else:
            shutil.copyfile(cached, level / "mesh.npz")
        deck(mesh)
    return base


def compute(base, mesh, connection, case):
    with cwd(base):
        work = Path("results") / mesh
        dest = work / "fixed" if connection == "fixed" else work / "joint" / case
        mark = dest / "complete.json"
        if mark.exists() and all(
            (dest / n).is_file() and (dest / n).stat().st_size
            for n in ["main.dat", "main.frd", "main.sta", "done.json"]
        ):
            return True
        start = time.monotonic()
        if connection == "fixed":
            run(dest)
        else:
            build(mesh, case)
            iterate(dest)
            read(dest)
        info = json.loads((dest / "done.json").read_text())
        info["elapsed"] = time.monotonic() - start
        mark.write_text(json.dumps(info))
        return False


if __name__ == "__main__":
    v, m, level, method, cases = sys.argv[1:6]
    ids = cases.split(",")
    folder = prepare(
        v, level, m, ids, json.loads(sys.argv[6]) if len(sys.argv) > 6 else {}
    )
    print(folder, flush=True)
    for case in ids if method == "joint" else ids[:1]:
        compute(folder, level, method, case)
