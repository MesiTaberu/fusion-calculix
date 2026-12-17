import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("docs/convergence.csv")
j = pd.read_csv("docs/joints.csv")
fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
for ax, key, unit, name in zip(
    axes,
    ["uz_abs", "steel_ip_vm"],
    ["mm", "MPa"],
    ["Top displacement", "Steel peak von Mises"],
):
    for case, color in [("LC02", "#186858"), ("LC04", "#b14e25")]:
        sub = d[d.case == case]
        ax.plot(sub.level, sub[key], "o-", label=case + " bonded", color=color)
        sub = j[(j.case == case) & (j.model == "joint")]
        ax.plot(
            sub.level,
            sub["top_mm" if key == "uz_abs" else "steel_vm"],
            "s--",
            label=case + " springs",
            color=color,
        )
    ax.set_title(name, loc="left")
    ax.set_ylabel(unit)
    ax.grid(axis="y", alpha=0.2)
    ax.spines[["right", "top"]].set_visible(False)
axes[0].legend(ncol=2, fontsize=8, loc="center")
fig.savefig("docs/convergence.png", dpi=170)
