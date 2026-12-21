from .aggregate import root
from .doe import edges, out
from .results import design
import numpy as np, pandas as pd, shutil
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "text.color": "#152d43",
    }
)


def save(fig, name):
    fig.savefig(out / name, dpi=155, bbox_inches="tight")
    plt.close(fig)


def sheet(name):
    fig, ax = plt.subplots(2, 1, figsize=(6, 9), layout="constrained")
    fig.suptitle(f"{name}    /    mm    /    one leg per tier", fontsize=15)
    for a, (tier, s) in zip(ax, design(name).items()):
        x, y = edges(s)
        R = s["profile"][1]
        D = s["diameter"]
        a.fill(
            np.r_[0, x, x[::-1], 0],
            np.r_[R, y, -y[::-1], -R],
            color="#cadddf",
            ec="#184457",
        )
        a.axhline(0, ls="--", lw=0.6, color="gray")
        a.axvline(
            s["ri"] / np.tan(np.deg2rad(40 if tier == "Upper" else 50)),
            lw=0.8,
            color="#9a4229",
        )
        for i, (u, v) in enumerate(s["xy"], 1):
            for radius, c in [(D, "#669599"), (0.55 * D, "white")]:
                a.add_patch(plt.Circle((u, v), radius, fc=c, ec="#284962", lw=0.7))
            a.text(u, v, str(i), ha="center", va="center", fontsize=8)
        a.set(
            xlim=(-3, 117),
            ylim=(-36, 36),
            aspect="equal",
            ylabel="Y",
            xlabel="X from virtual bend corner",
        )
        a.set_title(
            f"{tier}   {s['profile'][0]} × {2 * R} × {s['t']}   Ri {s['ri']}   {len(s['xy'])} × M{D}\nFront / rear  {s['front']} / {s['rear']}    bore {1.1 * D:.1f}    CSK {2 * D}"
        )
        a.text(
            0,
            -0.29,
            "  ".join(f"{j + 1} ({u:g},{v:g})" for j, (u, v) in enumerate(s["xy"][:3]))
            + "\n"
            + "  ".join(
                f"{j + 4} ({u:g},{v:g})" for j, (u, v) in enumerate(s["xy"][3:])
            ),
            transform=a.transAxes,
            fontsize=10,
            va="top",
        )
    save(fig, name + "-plan.png")
    d = root / name
    shutil.copyfile(d / "fields.png", out / (name + "-fields.png"))
    fig, ax = plt.subplots(2, 1, figsize=(6.5, 10), layout="constrained")
    for a, metric in zip(ax, ["axial", "shear"]):
        b = pd.read_csv(d / "0.3front1000.csv")
        table = b.pivot(index="label", columns="row", values=metric)
        im = a.imshow(
            table,
            aspect="auto",
            cmap="Blues",
            vmin=0,
            vmax=145 if metric == "axial" else 90,
        )
        for (i, j), v in np.ndenumerate(table.values):
            if np.isfinite(v):
                a.text(
                    j,
                    i,
                    f"{v:.1f}",
                    ha="center",
                    va="center",
                    color="white" if v > 0.55 * im.norm.vmax else "#102030",
                )
        a.set_yticks(range(len(table)), table.index, fontsize=8)
        a.set_xticks(range(len(table.columns)), table.columns + 1)
        a.set_title(f"{name}   |   {metric} N   |   front 1000 N   |   30%")
    save(fig, name + "-forces.png")


def summary():
    q = pd.read_csv(out / "ranking.csv", index_col=0)
    fig, ax = plt.subplots(3, 1, figsize=(6, 10), layout="constrained")
    a = ax[0]
    a.set_title("FEM   /   relative to D427E")
    for name, r in q.iterrows():
        a.scatter(
            r.kg, r.durable, s=40 * r["count"], c="#19766d" if r.pareto else "#aaa"
        )
        a.annotate(
            name,
            (r.kg, r.durable),
            xytext={
                "margin": (5, -8),
                "score": (5, 7),
                "plus": (-25, -9),
                "position": (-33, -9),
                "minus": (-1, 6),
                "trim": (-26, 6),
                "reference": (2, -9),
                "n2": (0, -10),
            }.get(name, (3, 3)),
            textcoords="offset points",
            fontsize=8,
        )
    a.set(xlabel="Steel mass ratio", ylabel="Durability index  (lower better)")
    a = ax[1]
    a.set_title("Screening   /   best so far")
    for method, g in pd.read_csv(out / "methods.csv").groupby("method"):
        a.plot(g.calls, g.best.cummin(), label=method)
    gp = pd.read_csv(out / "gp.csv")
    a.plot(gp.calls, gp.best, label="GP-EI")
    a.legend()
    a.set_xlabel("Model calls")
    a = ax[2]
    z = pd.read_csv(out / "sensitivity.csv").pivot(
        index="variable", columns="tier", values="share"
    )
    z.loc[z.max(axis=1).nlargest(9).index].plot.bar(
        ax=a, color=["#1d7976", "#eea855"], rot=25
    )
    a.set_title("Screening   /   permutation importance")
    save(fig, "search.png")


if __name__ == "__main__":
    summary()
    for name in pd.read_csv(out / "ranking.csv").id:
        sheet(name)
