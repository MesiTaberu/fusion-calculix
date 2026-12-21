from .search import out, np, pd, Path, yaml
from automation.d428.doe import edges
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def design(name):
    return yaml.safe_load(Path("trials", name, "conditions.yaml").read_text())["design"]


def panel(a, s, title, color="#b0dad8", numbers=True):
    x, y = edges(s)
    a.fill(
        np.r_[0, x, x[::-1], 0],
        np.r_[y[0], y, -y[::-1], -y[0]],
        fc=color,
        ec="#225064",
        lw=1.4,
    )
    a.axhline(0, color="#576169", ls="--", lw=0.6)

    for j, (u, v) in enumerate(s["xy"], 1):
        a.add_patch(Circle((u, v), 6, fc="#7794a1", ec="#264258", lw=1))
        a.add_patch(Circle((u, v), 3.3, fc="white", ec="#34556c", lw=0.6))
        if numbers:
            a.text(u, v, str(j), ha="center", va="center", size=7)
    a.set(xlim=(-2, 110), ylim=(-35, 35), aspect="equal")
    a.set_title(title, loc="left", size=11, weight="bold", color="#18374b")
    a.axis("off")


def main():
    names = sorted(p.name for p in Path("trials").glob("D429*"))
    fig, axs = plt.subplots(
        len(names), 2, figsize=(7, len(names) * 2.16), layout="constrained"
    )
    for row, name in zip(axs, names):
        for a, (side, s) in zip(row, design(name).items()):
            panel(
                a,
                s,
                name + "   " + side + "   " + str(len(s["xy"])) + " × M6",
                numbers=False,
            )
    fig.savefig(out / "library.png", dpi=148)
    plt.close(fig)


def finalists(win):
    fig, axs = plt.subplots(3, 2, figsize=(7.5, 7.4), layout="constrained")
    for row, id, title, clr in zip(
        axs,
        ["reference", "revB", win],
        ["D427E", "D428-trim B", win],
        ["#dce4ec", "#dce4ec", "#9cd9d4"],
    ):
        for a, (side, s) in zip(row, design(id).items()):
            panel(
                a,
                s,
                title
                + "   "
                + side
                + "   "
                + str(s["profile"][0])
                + " × "
                + str(2 * s["profile"][1]),
                clr,
            )
    fig.savefig(out / "compare.png", dpi=175)
    plt.close(fig)
    f = pd.read_csv(out / "forces.csv")
    f = f[(f.id == win) & (f.level == "A") & (f.load == "front1000")]
    fig, axs = plt.subplots(2, 2, figsize=(8.4, 9.5), layout="constrained")
    for row, metric, lim in zip(axs, ["axial", "shear"], [150, 85]):
        for a, clamp in zip(row, [1, 0.3]):
            m = f[f.retained == clamp].pivot(
                index="label", columns="row", values=metric
            )
            a.imshow(m, aspect="auto", cmap="BuPu", vmin=0, vmax=lim)
            for (i, j), v in np.ndenumerate(m.values):
                if np.isfinite(v):
                    a.text(
                        j,
                        i,
                        f"{v:.1f}",
                        ha="center",
                        va="center",
                        fontsize=8,
                        color="white" if v > lim * 0.55 else "#132434",
                    )
            a.set_yticks(
                range(len(m)), m.index if clamp == 1 else [""] * len(m), fontsize=8
            )
            a.set_xticks(range(m.shape[1]), m.columns + 1)
            a.set_title(f"{metric} N   /   {clamp:.0%}", loc="left", weight="bold")
    fig.suptitle(win + "    |    front 1000 N    |    mesh A")
    fig.savefig(out / "forces.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
