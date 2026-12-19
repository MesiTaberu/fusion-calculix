"""Orthotropic material preparation in MPa. No implicit isotropic fallback."""

from pathlib import Path
import numpy as np
import yaml

LIBRARY = Path(__file__).resolve().parents[1] / "config/material_library.yaml"
ORDER = "EL ER ET nuLR nuLT nuRT GLR GLT GRT".split()


def library():
    raw = yaml.safe_load(LIBRARY.read_text(encoding="utf8"))
    for material, required in [
        ("Oak", ORDER + ["rho", "nu_iso"]),
        ("Rubber", ORDER + ["rho", "nu_iso"]),
        ("Steel", ["E", "nu", "rho", "yield"]),
    ]:
        for key in required:
            r = raw[material][key]
            if (
                set(
                    "value unit source_url publication species moisture_content measurement_method measured_or_estimated confidence lower_bound upper_bound".split()
                )
                - r.keys()
            ):
                raise ValueError(f"Missing metadata {material}.{key}")
            unit = (
                "tonne/mm3"
                if key == "rho"
                else ("1" if key.startswith("nu") else "MPa")
            )
            if (
                r["unit"] != unit
                or not r["lower_bound"] <= r["value"] <= r["upper_bound"]
                or (unit != "1" and r["value"] <= 0)
            ):
                raise ValueError(f"Invalid {material}.{key}")
    return raw


def compliance(values):
    el, er, et, lr, lt, rt, glr, glt, grt = values
    s = np.diag(1 / np.array([el, er, et, glr, glt, grt], float))
    s[0, 1] = s[1, 0] = -lr / el
    s[0, 2] = s[2, 0] = -lt / el
    s[1, 2] = s[2, 1] = -rt / er
    if not np.isfinite(s).all() or np.linalg.eigvalsh(s).min() <= 0:
        raise ValueError("Invalid compliance")
    np.linalg.cholesky(np.linalg.inv(s))
    return s


def axes(L, R=(0, 1, 0), swap=False):
    L = np.asarray(L, float)
    R = np.asarray(R, float)
    if np.linalg.norm(L) < 1e-10:
        raise ValueError("Zero grain")
    L = L / np.linalg.norm(L)
    R = R - L * (L @ R)
    if np.linalg.norm(R) < 1e-10:
        raise ValueError("Radial axis parallel to grain")
    R /= np.linalg.norm(R)
    if swap:
        R = np.cross(L, R)
    q = np.array([L, R, np.cross(L, R)])
    if not np.allclose(q @ q.T, np.eye(3)) or not np.isclose(np.linalg.det(q), 1):
        raise ValueError("Invalid axes")
    return q


def apply(mat, geo, modes, factor=1.0, swap=False):
    if not np.isfinite(factor) or factor <= 0:
        raise ValueError("Invalid modulus multiplier")
    lib = library()
    if modes.get("steel", "isotropic") != "isotropic":
        raise ValueError("Steel must be isotropic")
    mat["Steel"].update({k: r["value"] for k, r in lib["Steel"].items()})
    geo["axes"] = {}
    for name in ("Oak", "Rubber"):
        mode = modes[name.lower()]
        row = mat[name]
        row.pop("engineering", None)
        v = [
            lib[name][k]["value"] * (1 if k.startswith("nu") else factor) for k in ORDER
        ]
        if name == "Rubber" and "rubber_constants" in geo:
            v = [
                x * (1 if k.startswith("nu") else factor)
                for k, x in zip(ORDER, geo["rubber_constants"], strict=True)
            ]
        scale = geo.get("wood_factor", {}).get(name, 1)
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError("wood_factor")
        v = [
            x if k.startswith("nu") else x * scale
            for k, x in zip(ORDER, v, strict=True)
        ]
        row.update(
            E=v[0], nu=lib[name]["nu_iso"]["value"], rho=lib[name]["rho"]["value"]
        )
        if mode == "isotropic":
            continue
        if mode == "transverse":
            v[1] = v[2] = 2 / (1 / v[1] + 1 / v[2])
            v[3] = v[4] = (v[3] + v[4]) / 2
            v[6] = v[7] = 2 / (1 / v[6] + 1 / v[7])
            v[8] = v[1] / (2 * (1 + v[5]))
        elif mode != "orthotropic":
            raise ValueError(mode)
        compliance(v)
        row["engineering"] = v
    for name, L in geo["grain"].items():
        q = axes(
            L,
            geo.get("radial", {}).get(name, [0, 1, 0]),
            swap ^ geo.get("swap_rt", {}).get(name, False),
        )
        geo["axes"][name] = q[:2].flatten().tolist()
