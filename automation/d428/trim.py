"""Finite differences of upper profile with the five-hole layout held."""

from .local import isolate
from .results import design, out, margin, Path, pd
from .cad import export


def run(name):
    rows = []
    for variant, k, dx in [
        ("short", 0, -6),
        ("neck", 2, -3),
        ("waist", 3, -4),
        ("tip", 4, -3),
        ("both", 0, -6),
    ]:
        spec = design(name)
        u = spec["Upper"]
        u["profile"][k] += dx
        if variant == "both":
            u["profile"][3] -= 4
        if margin(u) < 0:
            continue
        sub = Path(".femcache/trim") / (name + variant)
        export(sub, spec)
        for h in [3.3, 2.5]:
            row = isolate(name + variant, 300, h, folder=sub)[0]
            b = (
                pd.read_csv(out / (name + "-local.csv"))
                .query("h==@h and step==0")
                .iloc[0]
            )
            for key in ["grams", "uz", "p99", "peak"]:
                row[key + "_pct"] = 100 * (row[key] / b[key] - 1)
            rows.append(row)
            pd.DataFrame(rows).to_csv(out / (name + "-trim.csv"), index=False)


if __name__ == "__main__":
    import sys

    run(sys.argv[1])
