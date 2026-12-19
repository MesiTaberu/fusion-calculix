"""D1 theoretical flats. Inner virtual sharp corner is the length datum."""

import sys
import ezdxf, numpy as np, matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from pathlib import Path
from matplotlib import font_manager
from scripts.diamond import shape, BASE

name = sys.argv[1] if len(sys.argv)>1 else "D1"
out = BASE / name / "detail"
font = font_manager.FontProperties(fname="C:/Windows/Fonts/YuGothM.ttc")
ink = "#182b40"
teal = "#007b75"
orange = "#b74722"
L, W, r, a, y, z, t, Ri, K = 85, 60, 10, 16, 18, 75, 4.5, 4.5, 0.4
if name == "D6":
    L, W, r, a, y, z, t, Ri = 80, 52, 10, 16, 14, 70, 6, 6
if name == "D4":
    L, W, r, a, y, z, t, Ri = 75,48,10,16,12,65,6,6
if name == "D425":
    L,W,r,a,y,z,t,Ri=75,48,10,25,int(sys.argv[2]),int(sys.argv[3]),6,6
    out=BASE.parent/"D425"/f"Y{y}Q{z}"/"print"
    out.mkdir(exist_ok=True)
R, s, c = shape(L, W, r)


def flat(angle):
    ba = np.deg2rad(180 - angle) * (Ri + K * t)
    shift = ba / 2 - Ri / np.tan(np.deg2rad(angle / 2))
    H = 8 + shift
    D = L - r + shift
    th = np.arcsin(s)
    alpha = np.tan(th / 4)
    beta = np.tan((np.pi - 2 * th) / 4)
    # CCW from right flank at bend
    half = [
        (R, H, alpha),
        (R * c, H + R * s, 0),
        (r * c, D + r * s, beta),
        (-r * c, D + r * s, 0),
        (-R * c, H + R * s, alpha),
        (-R, H, 0),
    ]
    path = half + [(-u, -v, b) for u, v, b in half]
    holes = [
        (u, k * v)
        for k in (1, -1)
        for u, v in [(-y, a + shift), (y, a + shift), (0, z + shift)]
    ]
    doc = ezdxf.new("R2010")
    doc.units = 4
    m = doc.modelspace()
    for layer_name, col in [("CUT", 7), ("CSK_REF", 4), ("BEND_REF", 1)]:
        doc.layers.add(layer_name, color=col)
    m.add_lwpolyline(path, format="xyb", close=True, dxfattribs={"layer": "CUT"})
    m.add_line((-R, 0), (R, 0), dxfattribs={"layer": "BEND_REF"})
    for p in holes:
        for radius, layer in [(2.75, "CUT"), (5, "CSK_REF")]:
            m.add_circle(p, radius, dxfattribs={"layer": layer})
    file = out / f"{name}_{angle}.dxf"
    doc.saveas(file)
    assert not ezdxf.readfile(file).audit().has_errors
    from ezdxf.path import make_path

    xy = np.array(
        [list(pt)[:2] for pt in make_path(m.query("LWPOLYLINE")[0]).flattening(0.002)]
    )
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 210), ylim=(0, 297), aspect="equal")
    ax.axis("off")

    def label(x, v, text, size=9, color=ink, **kwargs):
        ax.text(
            x,
            v,
            text,
            fontproperties=font,
            fontsize=size,
            color=color,
            va="center",
            **kwargs,
        )

    label(14, 281, f"STAND   /   {name}      +      SS400    t{t:g}", 11, teal)
    label(
        14,
        266,
        ("上部" if angle == 80 else "下部") + f"金具　内角 {angle}°   × 4枚",
        19,
    )
    label(196, 280, "検討図   /   mm   /   1 : 1", 9, orange, ha="right")
    ax.plot([14, 196], [255, 255], color=ink, lw=0.9)
    x0, v0 = 65, 152
    ax.fill(x0 + xy[:, 0], v0 + xy[:, 1], color="#e7f2f2", ec=ink, lw=1.1)
    ax.plot([x0 - R - 6, x0 + R + 6], [v0, v0], color=orange, ls="--", lw=0.9)
    ax.plot([x0, x0], [v0 - D - r - 4, v0 + D + r + 4], color=teal, lw=0.5, ls="-.")
    for u, v in holes:
        X, Y = x0 + u, v0 + v
        for rad, col in [(5, teal), (2.75, ink)]:
            ax.add_patch(plt.Circle((X, Y), rad, fc="white", ec=col, lw=0.8))
        ax.plot([X - 4, X + 4], [Y, Y], color=teal, lw=0.35)
        ax.plot([X, X], [Y - 4, Y + 4], color=teal, lw=0.35)
    for yy in [v0 - D - r, v0 + D + r]:
        ax.plot([22, 62], [yy, yy], lw=0.5, color=ink)
    ax.annotate(
        "",
        (23, v0 + D + r),
        (23, v0 - D - r),
        arrowprops=dict(arrowstyle="<->", color=ink, lw=0.7),
    )
    label(17, v0, f"{2*(D+r):.2f}", 10, rotation=90, ha="center")
    ax.annotate(
        "",
        (65 - R, 55),
        (65 + R, 55),
        arrowprops=dict(arrowstyle="<->", lw=0.7, color=ink),
    )
    label(65, 49, f"最大幅 {W}", 10, ha="center")
    for i, (heading, lines) in enumerate(
        [
            (
                "01   穴中心  ( X, Y )",
                [
                    "原点は展開中心、上下対称",
                    f"左右   ( ±{y}, ±{a+shift:.2f} )",
                    f"先端   ( 0, ±{z+shift:.2f} )",
                    "6 × φ5.5 貫通",
                    "内側から φ10 × 90° 皿",
                ],
            ),
            (
                "02   曲げ条件",
                [
                    f"内 R{Ri:g}   /   外 R{Ri+t:g}",
                    f"曲げ角 {180-angle}°   /   K = 0.40",
                    f"曲げ代 {ba:.3f} mm",
                    "赤破線が曲げ中心",
                    "皿加工面が内側",
                ],
            ),
            (
                "03   成形後の基準",
                [
                    "内面の仮想交線から測る",
                    f"脚長 {L}   /   先端 R10",
                    f"根元側 2穴   {a} × 幅方向 ±{y}",
                    f"先端側 1穴   {z} × 幅中心",
                    f"肩 R{R:g}、直線で接続",
                ],
            ),
        ]
    ):
        Y = 236 - i * 64
        label(114, Y, heading, 11, teal)
        for j, line in enumerate(lines):
            label(114, Y - 11 - 7.6 * j, line, 9)
    ax.plot([14, 196], [36, 36], color=ink, lw=0.7)
    label(
        14,
        27,
        "発注前に曲げ代・金型・皿ねじ寸法・木部の逃げを加工先と照合。",
        9,
        orange,
    )
    label(14, 18, "DXF    CUT = 外形と貫通穴　｜　CSK_REF・BEND_REF は切断しない", 9)
    return fig


with PdfPages(out / (name + ".pdf")) as pdf:
    for angle in [80, 100]:
        fig = flat(angle)
        pdf.savefig(fig)
        fig.savefig(out / f"{name}_{angle}.png", dpi=120)
        plt.close(fig)
