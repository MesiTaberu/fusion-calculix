import numpy as np, json
from .solve import run, Path
from .post import dat


def beam(cant):
    # 6 consistently oriented quadratic tetrahedra around brick diagonal
    import itertools

    n, m, h = 60, 2, 4
    X = {}
    E = []

    def node(a):
        return X.setdefault(tuple(a), len(X) + 1)

    for p in itertools.product(range(n), range(m), range(h)):
        for order in itertools.permutations(range(3)):
            a = np.array(p) * 2
            t = [a, *list(a + 2 * np.eye(3, dtype=int)[list(order)].cumsum(0))]
            if np.linalg.det(np.array(t[1:]) - a) < 0:
                t[1], t[2] = t[2], t[1]
            E.append(
                [node(v) for v in t]
                + [
                    node((t[i] + t[j]) // 2)
                    for i, j in ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))
                ]
            )
    x = np.array(list(X)) * [5, 5, 5]
    out = Path("models") / ("cantilever" if cant else "simple")
    out.mkdir(exist_ok=True, parents=True)
    with (out / "main.inp").open("w") as f:
        f.write("*NODE,NSET=N\n")
        for i, row in enumerate(x):
            f.write(str(i + 1) + "," + ",".join(map(str, row)) + "\n")
        f.write("*ELEMENT,TYPE=C3D10,ELSET=B\n")
        for i, row in enumerate(E):
            f.write(str(i + 1) + "," + ",".join(map(str, row)) + "\n")
        f.write(
            "*MATERIAL,NAME=WOOD\n*ELASTIC\n12150.,0.3\n*SOLID SECTION,MATERIAL=WOOD,ELSET=B\n*BOUNDARY\n"
        )
        for i, (a, b, c) in enumerate(x, 1):
            if cant and a == 0:
                f.write(f"{i},1,3\n")
            if not cant and a in [0, 600] and c == 20:
                f.write(f"{i},3,3\n")
                if b == 10:
                    f.write(f"{i},2,2\n" + (f"{i},1,1\n" if a == 0 else ""))
        f.write("*STEP\n*STATIC\n*CLOAD\n")
        for j in range(5):
            f.write(f"{X[(120 if cant else 60, j, 4)]},3,-20.\n")
        f.write("*NODE FILE\nU\n*NODE PRINT,NSET=N\nU\n*END STEP\n")
    run(out)
    u = next(dat(out / "main.dat"))
    fe = -u[X[(120 if cant else 60, 2, 4)] - 1, -1]
    theory = 100 * 600**3 / ((3 if cant else 48) * 12150 * (20 * 40**3 / 12))
    return dict(theory_mm=theory, fe_mm=fe, error_pct=100 * (fe / theory - 1))


if __name__ == "__main__":
    result = dict(simple=beam(False), cantilever=beam(True))
    print(result)
    Path("docs").mkdir(exist_ok=True)
    Path("docs/beams.json").write_text(json.dumps(result, indent=2))
    assert max(abs(r["error_pct"]) for r in result.values()) < 3
