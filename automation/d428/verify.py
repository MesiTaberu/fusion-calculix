from .aggregate import root
from .plots import save, plt
from .doe import out
import numpy as np, pandas as pd


def compare():
    r = pd.read_csv(out / "runs.csv")
    r = r[(r.load == "front1000") & (r.retained == 0.3)].set_index("model")
    k = ["umax", "rotation", "T", "V", "steel", "pressure", "center"]
    tol = np.array([1, 1, 3, 3, 5, 5, 0.5])
    groups = []
    con = []
    for name in r.index:
        if "C-" + name not in r.index or "B-" + name not in r.index:
            continue
        levels = "ABC"
        if "D-" + name in r.index:
            levels += "D"
            if "E-" + name in r.index:
                levels += "E"
        a = r.loc[[name] + [i + "-" + name for i in levels[1:]]].copy()
        a["id"] = name
        a["level"] = list(levels)
        groups.append(a)
        for field, t in zip(k, tol):
            y = abs(a[field].to_numpy())
            delta = 100 * np.diff(y) / y[:-1]
            con.append(
                dict(
                    id=name,
                    metric=field,
                    A=y[0],
                    B=y[1],
                    C=y[2],
                    AB=delta[0],
                    BC=delta[1],
                    limit=t,
                    stable=max(abs(delta[:2])) <= t,
                    D=y[3] if len(y) > 3 else np.nan,
                    E=y[4] if len(y) > 4 else np.nan,
                    CD=delta[2] if len(delta) > 2 else np.nan,
                    DE=delta[3] if len(delta) > 3 else np.nan,
                    last=levels[-1],
                    last_two_stable=max(abs(delta[-2:])) <= t,
                    final_spread_pct=np.ptp(y[-3:]) * 100 / y[-1],
                    monotone=bool((delta > 0).all() or (delta < 0).all()),
                    spread_pct=np.ptp(y) * 100 / y[-1],
                )
            )
    z = pd.DataFrame(con)
    z.to_csv(out / "convergence.csv", index=False)
    q = pd.concat(groups)
    q.to_csv(out / "fine.csv")
    frame = q[q.level == "C"].set_index("id")
    imp = 100 * (1 - frame[k] / frame.loc["reference", k])
    imp.to_csv(out / "fine-gain.csv")
    fig, ax = plt.subplots(3, 1, figsize=(6, 9), layout="constrained")
    for a, key, label in zip(
        ax, ["umax", "V", "steel"], ["Displacement / mm", "Shear / N", "Steel / MPa"]
    ):
        for name in ["reference", "margin", "trim", "cost", "rotation"]:
            g = q[q.id == name]
            if len(g):
                a.plot(g.dof / 1e3, g[key], ".-", label=name)
        a.set_title(label)
        a.set_xlabel("DOF  × 1000")
    ax[0].legend(ncol=3, fontsize=8)
    save(fig, "mesh.png")


def preference():
    q = pd.read_csv(out / "ranking.csv", index_col=0)
    w = (
        pd.Series(
            dict(
                T=10,
                V=10,
                cv=5,
                wood=10,
                pressure=5,
                steel=5,
                good=7,
                bolt=8,
                umax=12,
                rotation=8,
                kg=6,
                count=5,
                cost=5,
                loss=2,
                robust=2,
            )
        )
        * 0.96
    )
    w["creep"] = 4
    q["creep"] = q.creep_mm / q.loc["reference", "creep_mm"]
    m = q[w.index].to_numpy()
    assert np.allclose(m @ w / 100, q.overall)
    rng = np.random.default_rng(428)
    a = rng.uniform(0.75, 1.25, (len(w), 20000)) * w.values[:, None]
    scores = m @ (a / a.sum(0))
    b = pd.DataFrame(index=q.index)
    b["share_first"] = np.bincount(scores.argmin(0), minlength=len(m)) / scores.shape[1]
    b["min"] = scores.min(1)
    b["max"] = scores.max(1)
    b.to_csv(out / "preferences.csv")
    from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

    sel = NonDominatedSorting().do(
        q[["kg", "durable", "stiff"]].to_numpy(), only_non_dominated_front=True
    )
    q.iloc[sel].to_csv(out / "pareto-fem.csv")


def sharing():
    rows = []
    for name in pd.read_csv(out / "ranking.csv").id:
        for load in ["front1000", "LC11", "base"]:
            for pre in ["1", "0.3"]:
                a = pd.read_csv(root / name / (pre + load + ".csv"))
                for label, b in a.groupby("label"):
                    t = b.axial.clip(lower=0)
                    rows.append(
                        dict(
                            id=name,
                            load=load,
                            retained=pre,
                            label=label,
                            n=len(t),
                            sum_T=t.sum(),
                            max_T=t.max(),
                            max_V=b.shear.max(),
                            cv=t.std(ddof=0) / t.mean() if t.sum() > 1e-5 else np.nan,
                            first_pair=t.iloc[:2].sum() / t.sum()
                            if t.sum() > 1e-5
                            else np.nan,
                            peak_share=t.max() / t.sum() if t.sum() > 1e-5 else np.nan,
                            slip=b.slip_mm.max(),
                        )
                    )
    pd.DataFrame(rows).to_csv(out / "sharing.csv", index=False)


if __name__ == "__main__":
    compare()
    preference()
    sharing()
