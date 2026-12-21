from .doe import out
import pandas as pd
from pathlib import Path


def report():
    def read(s):
        return pd.read_csv(out / (s + ".csv"))

    q = read("ranking").set_index("id")
    df = read("performance")
    g = df.query('retained==.3 and load=="front1000"').set_index("id").loc[q.index]
    w = q.index[0]
    pref = read("preferences").set_index("id")
    c = read("fine").query('level=="C"').set_index("id")
    z = read("convergence")
    cy = read("cycles").query("step==7").set_index("id")
    doc = ["# D428 ｜ 締結本数と金具輪郭の比較", ""]

    def say(*x):
        doc.extend([*x, ""])

    def table(header, rows):
        say(
            "|" + header + "|",
            "|" + "---|" * (1 + header.count("|")),
            *["|" + "|".join(map(str, line)) + "|" for line in rows],
        )

    def link(i):
        return f"[{i}]({i}-plan.png)"

    e_data = read("fine").query("level=='E'").set_index("id")
    if w in e_data.index and "reference" in e_data.index:
        diff = (
            e_data.loc[w, ["T", "V", "steel", "umax"]]
            / e_data.loc["reference", ["T", "V", "steel", "umax"]]
            - 1
        ) * 100
        failed = z[(z.id == "reference") & ~z.last_two_stable].metric.tolist()
        say(
            f"**最終細分化比較**　残存30%・前縁1000 Nで {w} はD427Eに対し最大軸力 {diff['T']:+.2f}%、せん断力 {diff.V:+.2f}%、鋼ピーク {diff.steel:+.2f}%、最大合成変位 {diff.umax:+.2f}%。",
            "D427Eの最終2区間での未達項目は "
            + (", ".join(failed) or "なし")
            + "。未達項目の差は優劣保留。上側の根元2本への集中が残る。締結本数とコストは増えるため、量産前に実材の引抜きと繰返し後の軸力保持を確認する。",
        )
    say(
        f"**総合候補は {w}**。D427Eを reference と表記。{len(g)}案を同一の全体モデル条件で比較した。設計順位はAメッシュで統一。細分化による変化は後段に併記。安全性と実寿命は判定保留。",
        "[設計変数・制約・出典・評価式・再現方法](method.md)　[全結果](performance.csv)　[対基準の改善率](improvement.csv)　[全順位](ranking.csv)",
        f"![総合候補の寸法]({w}-plan.png)",
    )
    say(
        "上側の長さを112から106 mmに短縮し、輪郭の中間制御量を22.6から18.6 mmにした trim を選定。上部単体は385.0 → 355.7 g。2.5 mm単体治具で変位+0.18%、99百分位応力+1.36%。全体で margin との総合差は0.3ポイント未満。性能差の実証はできておらず、重量差を主な選定理由とした。上下2本ずつの cost は工数優先の別候補。"
    )
    say(
        "## 部門別候補",
        "指標はD427Eを1とし小さいほど有利。耐久性は相対指標。コストは仮想指標。締結本数が同じ場合は総合点を優先。",
    )
    table(
        "部門|案|上/下|指標|改善率",
        [
            [
                title,
                link(j),
                f"{g.nu[j]}/{g.nl[j]}",
                f"{q.loc[j, k]:.4f}",
                f"{100 * (1 - q.loc[j, k]):+.2f}%",
            ]
            for title, k in zip(
                "総合 剛性 耐久指標 軽量 コスト 最少本数 加工誤差".split(),
                "overall stiff durable kg cost count robust".split(),
            )
            for j in [q[k].idxmin()]
        ],
    )
    say(
        "重みを±25%変えた2万通りでの首位割合は "
        + "、".join(f"{n} {v:.1%}" for n, v in pref.share_first.items() if v > 0.001)
        + "。[重み感度](preferences.csv)。信頼確率ではない。"
    )
    say(
        "## 前縁1000 N・平均締結力30%",
        "全ケースに自重と常設100 N。Tは最大軸力、Vは最大せん断力。最大変位は全体の合成値。各列の極値は同じ締結点とは限らない。",
    )

    def stats(ix):
        table(
            "案|本数計|T N|V N|鋼 MPa|変位 mm|鋼 kg",
            [
                [
                    link(i),
                    v["count"],
                    f"{v['T']:.1f}",
                    f"{v.V:.1f}",
                    f"{v.steel:.1f}",
                    f"{v.umax:.3f}",
                    f"{v.kg:.3f}",
                ]
                for i, v in g.loc[ix].iterrows()
            ],
        )

    stats(g.index)
    say(
        "### 穴数と変更箇所の切り分け",
        "n2〜n6は上下同本数で形状も調整した案。minus は先端穴を削除、plus は中間穴を追加。既存穴を保持。position は穴位置のみ、profile は輪郭のみ。",
    )
    stats(["reference", "minus", "plus", "position", "profile"])
    say("[穴数別](counts.csv)　[単独変更](ablation.csv)　[幾何検査](geometry.csv)")
    say(
        "## 総合候補とD427Eの全体応答",
        "最大変位・回転角・木部応力比も併記。木部は方向別の参考強度がある成分のみ。",
    )
    table(
        "案|残存|条件|変位 mm|回転 °|木部比|面圧 MPa",
        [
            [
                i,
                f"{v.retained:.0%}",
                v.load,
                f"{v.umax:.3f}",
                f"{v.rotation:.3f}",
                f"{v.wood:.3f}",
                f"{v.pressure:.3f}",
            ]
            for i in ["reference", w]
            for _, v in df[df.id == i].iterrows()
        ],
    )
    share = (
        read("sharing")
        .query('retained==.3 and load=="front1000" and label=="UpperRFront_SideR"')
        .set_index("id")
    )
    say(
        "### 右前上部・側板側の分担",
        "前縁1000 N、残存30%。この翼の引張力合計に対する負担割合。全ねじの変動係数で採点した場合と同じ傾向になるとは限らない。",
    )
    table(
        "案|最大1本|穴1＋2|翼内変動係数|滑り mm",
        [
            [
                i,
                f"{v.peak_share:.1%}",
                f"{v.first_pair:.1%}",
                f"{v.cv:.3f}",
                f"{v.slip:.3f}",
            ]
            for i, v in share.loc[
                ["reference", "margin", "trim", "cost", "rotation"]
            ].iterrows()
        ],
    )
    say(
        "trim は根元2本に引張力が集中し、最大1本の負担割合が下がっても翼内変動係数が増えた。根元穴周辺を実測の優先箇所とする。[各翼と荷重の集計](sharing.csv)"
    )
    say(
        f"![荷重分担]({w}-forces.png)",
        f"![変位・応力・寿命外挿]({w}-fields.png)",
        "寿命図は実験の応力範囲外での外挿。実寿命として使用不可。",
    )
    say(
        "## 細分化と接触モデル",
        "Cメッシュ、低下後前縁1000 N。未達はA→B、B→Cの少なくとも一方で変化率が目標超過。",
    )
    table(
        "案|千自由度|T N|V N|鋼 MPa|変位 mm|未達",
        [
            [
                i,
                round(v.dof / 1000),
                f"{v['T']:.1f}",
                f"{v.V:.1f}",
                f"{v.steel:.1f}",
                f"{v.umax:.3f}",
                ", ".join(z[(z.id == i) & ~z.stable].metric) or "なし",
            ]
            for i, v in c.iterrows()
        ],
    )
    say(
        "![収束](mesh.png)",
        "[収束率](convergence.csv)　[Cの改善率](fine-gain.csv)　[反力・計算時間・メモリ](runs.csv)",
    )
    if w in c.index:
        gain = read("fine-gain").set_index("id").loc[w]
        case = c.loc[w]
        run = read("runs")
        say(
            f"**{w} と D427E のC比較**　軸力 {gain['T']:.1f}%減、せん断力 {gain.V:.1f}%減、鋼ピーク {gain.steel:.1f}%減、全体最大変位 {-gain.umax:.1f}%増。天板鉛直最大 {case.uz:.3f} mm、中央 {abs(case.center):.3f} mm。SS400の仮定降伏点245 MPaを鋼ピークで割った参考比 {245 / case.steel:.2f}。局所治具試験や木部の余裕とは別の指標。",
            f"この載荷段階は {case.seconds / 60:.1f} 分、ソルバーのピーク {case.peak_MiB / 1024:.2f} GiB。全 {len(run)} 平衡行の最大反力残差 {run.residual_N.max():.3g} N、最大モーメント残差 {run.moment_Nmm.max():.3g} N mm。重複した初期状態を含む。",
        )
    fine = read("fine")
    if set(fine.query("level=='E'").id) >= {"reference", w}:
        say(
            "### 追加細分化 D・E",
            "圧力と回転の検証用にDとEを追加。C→DとD→Eの両方で判定。Eの全体・鋼・穴寸法は18/4/1.8 mm。",
        )
        e = fine[fine.level == "E"].set_index("id")
        table(
            "案|水準|千自由度|分|GiB|回転 °|圧 MPa",
            [
                [
                    v.id,
                    v.level,
                    round(v.dof / 1000),
                    f"{v.seconds / 60:.1f}",
                    f"{v.peak_MiB / 1024:.2f}",
                    f"{v.rotation:.4f}",
                    f"{v.pressure:.4f}",
                ]
                for v in fine.itertuples()
                if v.id in ["reference", w] and v.level in "CDE"
            ],
        )
        table(
            "指標・絶対値|D427E・E|trim・E|増減|C→D|D→E|trim収束",
            [
                [
                    k,
                    f"{abs(e.loc['reference', k]):.4f}",
                    f"{abs(e.loc[w, k]):.4f}",
                    f"{100 * (e.loc[w, k] / e.loc['reference', k] - 1):+.2f}%",
                    f"{v.CD:+.2f}%",
                    f"{v.DE:+.2f}%",
                    "達成" if v.last_two_stable else "未達",
                ]
                for k, v in z[z.id == w].set_index("metric").iterrows()
            ],
        )
        say(
            "umax は全体最大変位、center は天板中央鉛直変位、rotation は接合部回転。T は軸力、V はせん断力、steel は鋼ピーク、pressure は接触圧。未達の指標は判定保留。"
        )
    say(
        "### 面対面摩擦接触の3回目",
        "前縁1000 N時の天板中央変位の絶対値、最大接触圧、鋼Goodman振幅。列は公称100 N / 30 N。主解析の平均残存率制御と異なる。",
    )

    def pair(i, k):
        return " / ".join(
            f"{abs(cy.loc[t + i, k]):.4f}" if t + i in cy.index else "—"
            for t in ["native-", "relaxed-"]
        )

    table(
        "案|中央 mm|圧 MPa|振幅 MPa",
        [
            [i, *[pair(i, k) for k in ["center_z", "pressure_MPa", "peak_goodman"]]]
            for i in q.index
            if "native-" + i in cy.index
        ],
    )
    say(
        "[接触履歴](cycles.csv)　[長期仮定の損傷指標](spectrum.csv)",
        "### 10年想定のシナリオ",
        "常設荷重下の中央たわみと別計算の初期締結時スペクトルによる参考損傷値。実寿命、鬼目ナット耐力、累積緩みは定量判定不能。",
    )
    table(
        "案|10年中央 mm|鋼 D|ボルト D",
        [
            [i, f"{q.loc[i, 'creep_mm']:.4f}", f"{v.Dsteel10:.2g}", f"{v.Dbolt10:.2g}"]
            for i, v in read("spectrum").set_index("id").iterrows()
        ],
    )
    say(
        "## 探索と形状感度",
        "![探索](search.png)",
        "[一次パレート](pareto.csv)　[FEMの3指標パレート](pareto-fem.csv)　[感度](sensitivity.csv)　[探索履歴](methods.csv)　[局所形状](margin-trim.csv)",
    )
    say(
        "## 図面・解析条件",
        "DXFは上・下各金具の片翼平面。折り曲げ加工前の展開図ではない。分担図の番号は各翼の図面と一致。単体CSVにはBESOの各反復を含む。",
    )
    table(
        "案|3D|DXF|条件|図|局所",
        [
            [
                link(i),
                f"[STEP]({d}/model.step)",
                f"[上]({d}/Upper.dxf) [下]({d}/Lower.dxf)",
                f"[YAML]({d}/conditions.yaml)",
                f"[分担]({i}-forces.png) [分布]({i}-fields.png)",
                f"[単体]({i}-local.csv)",
            ]
            for i in q.index
            for d in ["../../../trials/" + i]
        ],
    )
    if (out / "sources.csv").exists():
        say("[解析元とハッシュ](sources.csv)　[反復履歴](iterations.csv)")
    say(
        "## Actions",
        "　".join(
            f"[{i}](https://github.com/MesiTaberu/fusion-calculix/actions/runs/{i})"
            for i in Path("verification/collect.ids").read_text().split()
        ),
    )
    (out / "README.md").write_text("\n".join(doc), encoding="utf8")


if __name__ == "__main__":
    report()
