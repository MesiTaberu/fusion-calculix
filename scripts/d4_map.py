"""D4 integration point stress map on the actual bend section and on both legs."""

from scripts.d4_vv import out, geo, interfaces, gauss_order, GP, vm, json, Path, np
import matplotlib.pyplot as plt
import matplotlib as mpl

mpl.rcParams["font.family"] = "Yu Gothic"
for file in sorted(out.glob("B_LC*.json")):
    r = json.loads(file.read_text())
    f = Path(".femcache/jobs") / r["job"] / "results/fine/joint" / r["case"]
    m = np.load(f / "split.npz")
    x, e, p, names = [m[k] for k in ("x", "e", "p", "names")]
    sol = np.load(f / "solution.npz")
    u, ip = sol["u"], sol["ip"]
    part = r["all_part"]
    sel = p == list(names).index(part)
    order, err = gauss_order(x, e[sel], u, ip[sel], 205000, 0.30)
    xyz = (GP[order] @ x[e[sel, :4]]).reshape(-1, 3)
    s = vm(ip[sel]).ravel()
    fig, axs = plt.subplots(3, 1, figsize=(7, 10), layout="constrained")
    fig.suptitle(
        f"D4   /   {r['case']}    {part}     最大 {max(s):.2f} MPa", weight="bold"
    )

    def plot(ax, X, Y, title, mask):
        ix = np.flatnonzero(mask)
        ix = ix[np.argsort(s[ix])]
        g = ax.scatter(
            X[ix], Y[ix], s=6, c=s[ix], vmin=0, vmax=40, cmap="inferno", linewidths=0
        )
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11)
        ax.tick_params(labelsize=8)
        return g

    for i, j, N, b, a in interfaces(x, e, p, names, geo):
        if a is None or names[i] != part:
            continue
        g = xyz - b - 6 * N
        q = g @ a
        k = 6 / np.tan(np.deg2rad(40 if part.startswith("Upper") else 50))
        ax = axs[int(j >= 2)]
        plot(ax, q, g[:, 1], names[j] + "   /   平坦部の板厚方向投影  (mm)", q >= k)
        for q0, y0 in [(16, 12), (16, -12), (65, 0)]:
            for radius in [2.75, 5]:
                ax.add_patch(
                    plt.Circle((q0, y0), radius, color="#338697", fill=False, lw=0.7)
                )
        if j < 2:
            X = q
            Z = g @ N
    h = plot(axs[2], X, Z, "曲げ部付近の幅方向投影  (mm)", (X < 29) & (abs(Z) < 21))
    fig.colorbar(
        h,
        ax=axs,
        label="積分点ミーゼス応力  (MPa)   /   高応力点を前面に表示",
        extend="max",
    )
    fig.savefig(out / (r["case"] + ".png"), dpi=200)
    plt.close(fig)
