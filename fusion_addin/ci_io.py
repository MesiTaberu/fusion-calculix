"""Plain Python helpers for Fusion; no scientific libraries or shell extraction."""

import json, hashlib, zipfile, re, math
from pathlib import PurePosixPath


def variant_path(root, name):
    return root / "variants" / dict(v02="flat", v03="v03",v03_6100="v03_6100",d425="d425")[name]


def fingerprint(root, name):
    return hashlib.sha256(
        (variant_path(root, name) / "cad/stand.step").read_bytes()
    ).hexdigest()


def inventory(root, name):
    return json.loads(
        (variant_path(root, name) / "cad/parts.json").read_text(encoding="utf8")
    )


def compatible(parts, actual):
    if set(parts) != set(actual):
        return False
    for name, p in parts.items():
        b = actual[name]
        if not math.isclose(p["volume"], b["volume"], rel_tol=2e-5):
            return False
        if any(
            abs(p[k][i] - b[k][i]) > 0.025
            for i in range(3)
            for k in ("min", "max", "cog")
        ):
            return False
    return True


def validate(root, m, d):
    v = m["variant"]
    if v not in ["v02", "v03","v03_6100","d425"] or m["units"] != "mm" or m["origin"] != [0, 0, 0]:
        raise ValueError("Unexpected variant, origin or unit")
    lf = (variant_path(root, v) / "cad/stand.step").read_bytes().replace(b"\r\n", b"\n")
    if m["step_sha256"] not in {
        hashlib.sha256(buf).hexdigest() for buf in (lf, lf.replace(b"\n", b"\r\n"))
    }:
        raise ValueError("STEP SHA-256 mismatch")
    p = inventory(root, v)
    if len(d["names"]) != len(p) or set(d["names"]) != set(p):
        raise ValueError("Component mismatch")
    x = d["x"]
    for j in range(3):
        for k, fn in [("min", min), ("max", max)]:
            if abs(fn(q[j] for q in x) - fn(a[k][j] for a in p.values())) > 1:
                raise ValueError("Extent mismatch")
    if not len(x) == len(d["u"]) == len(d["ids"]):
        raise ValueError("Coordinate count")
    if len(d["tri"]) != len(d["parts"]) or not all(
        0 <= i < len(x) for t in d["tri"] for i in t
    ):
        raise ValueError("Bad triangle indices")
    return d


def index(path):
    """Keep the archive unopened between uses. Never extract user paths."""
    with zipfile.ZipFile(path) as z:
        files = z.namelist()
        if len(files) != len(set(files)):
            raise ValueError("Duplicate filenames")
        items = {}
        for f in files:
            p = PurePosixPath(f)
            if not re.fullmatch("LC[0-9]{2}\\.surface\\.json", p.name):
                continue
            mf = str(p.with_name("metadata.json"))
            if z.getinfo(mf).file_size > 2**20 or z.getinfo(f).file_size > 80 * 2**20:
                raise ValueError("Oversized data")
            m = json.loads(z.read(mf))
            key = " / ".join(
                [str(m[k]) for k in ("variant", "material", "connection", "mesh")]
                + [p.name.split(".")[0], str(m.get("study_id", "base"))]
            )
            if key in items:
                key += " (" + str(len(items)) + ")"
            items[key] = (path, f, m)
    if not items:
        raise ValueError(
            "Select the Fusion artifact ZIP with metadata.json and LCxx.surface.json"
        )
    return items


def load(root, item):
    path, f, m = item
    with zipfile.ZipFile(path) as z:
        if z.getinfo(f).file_size > 80 * 2**20:
            raise ValueError("Oversized data")
        return validate(root, m, json.loads(z.read(f)))


def difference(a, b):
    if a["x"] != b["x"] or a["tri"] != b["tri"] or a["names"] != b["names"]:
        raise ValueError(
            "Difference requires identical surface topology and coordinates"
        )
    return dict(
        a,
        u=[[v - w for v, w in zip(x, y)] for x, y in zip(a["u"], b["u"])],
        fields={
            k: [v - w for v, w in zip(a["fields"][k], b["fields"][k])]
            for k in a["fields"]
        },
    )


def map_d425(expected, bodies, assembly=None):
    # STEP imports can have generated names and an arbitrary body order.
    if len(bodies) not in (12,108) or len(expected)!=12:
        return {}
    if len(bodies)==108:
        if not assembly or len(assembly)!=108:
            return {}
        remaining=list(assembly.values())
        for b in bodies:
            ids=[i for i,v in enumerate(remaining) if compatible({'p':v},{'p':b})]
            if len(ids)!=1:
                return {}
            remaining.pop(ids[0])
    result={}
    for b in bodies:
        hits=[key for key,val in expected.items() if compatible({key:val},{key:b})]
        if len(hits)>1 or (hits and hits[0] in result):
            return {}
        if hits:
            result[hits[0]]=b
    return result if len(result)==12 else {}
