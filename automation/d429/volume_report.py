from .visual import design, panel, plt, Path, pd, np
from .equal import volume
from hashlib import sha256
import json

out = Path("docs/results/d430")
out.mkdir(exist_ok=True)
names = {
    "reference": "D427E",
    "D430eq": "D430 等体積",
    "D430ctrl": "D430 48本",
    "D430iso": "角丸 t6",
    "D430std": "D430 元案",
}
raw = Path(".femcache/data429")
old = out.parent / "d428"


def geometry():
    fig, axs = plt.subplots(4, 2, figsize=(8, 11), layout="constrained")
    data = []
    for i, name in enumerate(names):
        d = design(name)
        vol = volume(Path("trials") / name / "model.step")
        data.append(
            dict(
                id=name,
                mm3=vol,
                kg=vol * 7.85e-6,
                t=d["Upper"]["t"],
                bolts=sum(len(s["xy"]) * 8 for s in d.values()),
            )
        )
        if i == 4:
            continue
        for ax, (k, s) in zip(axs[i], d.items()):
            panel(
                ax,
                s,
                f"{'D427E' if not i else name}  {k}  t{s['t']:.3f}",
                "#d2dfe6" if not i else "#b0dad8",
            )
    fig.savefig(out / "profiles.png", dpi=165)
    plt.close(fig)
    geom = pd.DataFrame(data)
    assert geom.iloc[:4].mm3.max() - geom.iloc[:4].mm3.min() < 0.1
    geom.to_csv(out / "volume.csv", index=False)


def collect():
    a = pd.read_csv(old / "runs.csv")
    rows = [
        a[a.model.isin(["reference", "B-reference", "C-reference"])].assign(
            id="reference"
        )
    ]
    m = pd.read_csv(old / "performance.csv")
    ip = [m[m.id == "reference"]]
    c = pd.read_csv(old / "cycles.csv")
    cycles = [c[c.id == "relaxed-reference"].assign(id="reference")]
    for f in sorted(raw.glob("*D430*-*/comparison.csv")):
        p = f.parent
        if not (p / "ok").exists():
            continue
        meta = json.loads((p / "manifest.json").read_text())
        name = meta["model"]
        for file, key in [("model.step", "step"), ("conditions.yaml", "conditions")]:
            b = (Path("trials") / name / file).read_bytes().replace(b"\r\n", b"\n")
            assert sha256(b).hexdigest() == meta[key]
        x = pd.read_csv(f)
        if p.name.startswith("relaxed"):
            z = pd.read_csv(p / "contact/front1000.csv")
            assert z.step.tolist() == list(range(1, 9))
            cycles.append(z.assign(id=name))
            continue
        if (p / "metrics.csv").exists():
            ip.append(pd.read_csv(p / "metrics.csv"))
        if len(x) not in (3, 6):
            continue
        z = x[x.load == "base"].set_index("retained").avg_N
        assert abs(z[0.3] - 0.3 * z[1]) < 0.003
        rows.append(x.assign(id=name, sha=meta["sha"]))
    a = pd.concat(rows, ignore_index=True)
    a["level"] = a.tag.str[0]
    assert not a.duplicated(["id", "level", "load", "retained"]).any()
    assert (
        a.residual_N.abs().max() < 0.05
        and a.moment_Nmm.abs().max() < 1
        and a.minJ.min() > 0
        and a.floor.abs().max() < 1e-7
    )
    assert a.curve_error.abs().max() < 0.01 and a.contact_error.abs().max() < 1e-6
    a["yield_ratio"] = 245 / a.steel
    assert len(a) == 57 and sum(map(len, ip)) == 20 and sum(map(len, cycles)) == 24
    a.to_csv(out / "runs.csv", index=False)
    pd.concat(ip).to_csv(out / "material.csv", index=False)
    pd.concat(cycles).to_csv(out / "contact.csv", index=False)


def report():
    a = pd.read_csv(out / "runs.csv")
    geom = pd.read_csv(out / "volume.csv")
    ip = pd.read_csv(out / "material.csv")
    c = pd.read_csv(out / "contact.csv")
    lines = [
        """# D427EとD430　鋼材の正味体積をそろえた比較

**前縁1000 N、締結力70%低下時**　同じ鋼材量でD430はD427Eより鋼のピーク応力が4.8%高く、最大変位が約0.04 mm大きい。反対にボルト最大軸力が24.3%、最大せん断力が31.6%下がる。初期状態と複合荷重でも傾向は同じ。鋼の降伏余裕と剛性を重視するならD427E、締結部のピーク荷重低減ならD430。

板厚6 mmで幅と締結条件を合わせた角丸案では、D427E比で鋼応力が2.8%低下し、最大軸力が6.6%増えた。外形だけで優劣は決まらない。D430の48本案でも締結部の負担は下がるが、板厚・曲げR・取付位置も変わるので本数単独の効果は分離できない。

![形状](profiles.png)

鋼板8枚の曲げR・皿穴・貫通穴を含むSTEPを再読込し、金具だけの体積を集計。木部、ボルト、鬼目ナットは含めない。D430元案のみ体積が8.65%多い。等体積板厚は比較用の計算寸法。

- [D427E](../../../trials/reference) は101×50、内R6、M6片面3本。
- [D430 等体積](../../../trials/D430eq) は上106×62先端R24、下80×64先端R21、内R6.5。上5本、下3本。後側は鏡像。
- [D430 48本](../../../trials/D430ctrl) はD430外形にD427Eの穴と取付位置、曲げ内Rを適用。
- [角丸 t6](../../../trials/D430iso) はD427Eと同じ板厚・根元幅・穴・取付位置・内R。先端R20、長さ80.342 mm。輪郭変更の比較用。
- [D430 元案](../../../trials/D430std) は64本、板厚4.5 mm。
"""
    ]

    def table(f, cols, labels):
        lines.append("\n|" + labels + "|\n|" + "---|" * len(cols.split()))
        for row in f[cols.split()].itertuples(index=False, name=None):
            lines.append(
                "|"
                + "|".join(
                    names.get(x, x) if isinstance(x, str) else f"{x:.3f}" for x in row
                )
                + "|"
            )

    table(geom, "id mm3 kg t bolts", "案|体積 mm³|質量 kg|厚 mm|本数")
    lines.append("""
## 前縁1000 N、残存30%　細分化C

自重と常設100 Nを含む。底板下面固定、直交異方性木材、圧縮接触、引張限定等価締結、座面せん断上限。初期設定100 N/本から常設時の平均締結力を30%に調整して載荷。水平荷重なし。σは鋼ピーク、TとVは締結部の最大軸力と最大せん断力、uは最大合成変位。245/σは仮定したSS400降伏点との比で、破壊荷重倍率を表さない。""")
    f = a.query("retained==.3 and load=='front1000'")

    def roworder(q):
        return q.set_index("id").reindex(names).dropna(subset=["steel"]).reset_index()

    h = roworder(f[f.level == "C"])
    table(
        h,
        "id steel yield_ratio T V umax rotation pressure",
        "案|σ MPa|245/σ|T N|V N|u mm|回転 °|接触圧 MPa",
    )
    lines.append(
        "\n## メッシュ間の差\n\nA・B・Cの全体／鋼／穴近傍指定寸法は36／8／3.8、29／6.5／3、22／5／2.2 mm。ピーク位置が変わるため隣接変化率は誤差上限ではない。"
    )
    table(
        f.sort_values(["id", "level"]),
        "id level steel T V umax",
        "案|網|σ MPa|T N|V N|u mm",
    )
    for load in ("front1000", "LC11"):
        for r in (1, 0.3):
            lines.append(f"\n## {load} 残存{r:.0%}　A")
            table(
                roworder(ip[(ip.load == load) & (ip.retained == r)]),
                "id steel T V umax wood",
                "案|σ MPa|T N|V N|u mm|木部応力比",
            )
    lines.append("""
LC11は全面400 N＋前縁500 N。木部応力比は方向別応力を暫定強度で割った最大値。割裂・引抜き耐力、永久変形、疲労寿命は未判定。

## 独立した面接触検算

公称30 Nの力対と固定接線剛性、μ0.3、20 N/mm³。前縁1000 Nを3回載荷・除荷した最終ピーク。主解析と締結モデルが異なる。""")
    table(
        c[c.step == 7],
        "id center_z pressure_MPa max_gap relative_tangent_mm",
        "案|中央Z mm|接触圧 MPa|離間 mm|接線変位 mm",
    )
    lines.append(
        "\n[体積](volume.csv) ・ [解析結果](runs.csv) ・ [材料](material.csv) ・ [摩擦接触](contact.csv) ・ [解析手法](../d428/method.md)"
    )
    lines.append("""
## 検算の記録

D427Eは既存の保存値を使用。[D430主解析](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50811975803)・[細分化と摩擦接触](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50811975694)・[角丸主解析](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50812153101)・[角丸細分化](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50812153010)。中間メッシュBの1件はパッケージ取得時の403で停止し、[再実行](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50812338255)で成功した。

独立した摩擦接触検算では等体積D430の中央沈み込みと最大離間がD427Eより大きい。最大接触圧の順位は主解析と逆転し、接触圧の優劣は保留。実測破壊荷重は未確認。
""")
    (out / "README.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    geometry()
    collect()
    report()
