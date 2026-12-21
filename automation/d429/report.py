from .visual import pd, out
from .compare import history
import sys


def report(win):
    f = pd.read_csv(out / "results.csv")
    ids = ["reference", "trim", "revB", win]
    names = dict(zip(ids, ["D427E", "D428-trim", "Rev.B", win]))
    a = f[f.id.isin(ids)]
    lines = []

    def section(df, cols, header):
        lines.append("\n|" + header + "|\n|" + "---|" * len(cols))
        for row in df[cols].itertuples(index=False, name=None):
            lines.append(
                "|"
                + "|".join(
                    names.get(x, x) if isinstance(x, str) else f"{x:.3f}" for x in row
                )
                + "|"
            )

    lines.append(f"""# D429　自由輪郭と締結配置

Fusionで開いていた D428-trim Rev.B を基準とした比較。旧D428-trimは前後配置が異なるため別に掲載。総合候補は **{win}**。発注承認前の検討モデル。

### 選定結果

締結部のピーク荷重を優先するなら D429O を推奨する。前縁1000 N・残存30%のCでRev.B比、最大軸力は6.7%、最大せん断力は10.0%低下。上部側板側の最大分担率もAで48.5%から43.8%に低下した。鋼ピークは約11%上がり、質量は約130 g増えた。最大変位の差は0.004 mm程度で、細分化による変動と比べても剛性改善とは判定できない。

接触圧の変化率はAからBで目標5%をわずかに超えた。独立の摩擦接触計算でも公称30 Nで中央変位・接触圧はRev.Bとほぼ同等。締結反力の低下がそのまま耐久寿命の延長を示すとはいえない。

![片脚の輪郭と穴番号](compare.png)

[全体STEP](../../../trials/{win}/model.step) ・ [条件](../../../trials/{win}/conditions.yaml) ・ [左前上部](Upper.step) ・ [左前下部](Lower.step) ・ [穴座標](holes.csv) ・ [上片脚DXF](../../../trials/{win}/Upper.dxf) ・ [下片脚DXF](../../../trials/{win}/Lower.dxf)

後ろは前の鏡像。DXFは片脚の輪郭確認用で、曲げ代込みの展開図には使えません。SS400 t4.5、内R6.5、M6通しφ6.6、皿φ12×90°。下穴φ8.8深さ14、木材背面残り11.5 mm。上部は前後端から103、下部90 mm。木部の掘り込みも形状に追従。

## 全体解析

底面固定、自重と常設100 Nを含む。直径100 mmの前縁中央1000 N、または全面400 N＋前縁500 N。水平荷重なし。初期入力100 N/本。常設時の平均軸力を初期の30%に再調整してから載荷。各ボルトの載荷時軸力は独立に変化する。TとVは各最大軸力とせん断力 N、σは鋼の最大ミーゼス応力 MPa、uは最大合成変位 mm、pは最大接触圧 MPa。各最大値の発生位置は異なる場合がある。""")
    for load, title in [("front1000", "前縁1000 N"), ("LC11", "複合900 N")]:
        for r in (1, 0.3):
            lines.append(f"\n### {title}　残存{r:.0%}　A")
            h = (
                a.query("level=='A' and load==@load and retained==@r")
                .set_index("id")
                .loc[ids]
                .reset_index()
            )
            section(
                h,
                ["id", "T", "V", "steel", "umax", "pressure", "kg"],
                "案|T|V|σ|u|p|金具8枚 kg",
            )
    lines.append(
        "\n## 細分化　前縁1000 N、残存30%\n\n全体・金具・穴近傍の指定寸法 mm は A 36/8/3.8、B 29/6.5/3、C 22/5/2.2。"
    )
    h = a.query(
        "level in ['A','B','C'] and load=='front1000' and retained==0.3"
    ).sort_values(["id", "level"])
    section(
        h, ["id", "level", "T", "V", "steel", "umax", "pressure"], "案|網|T|V|σ|u|p"
    )
    d = h[h.id == win].set_index("level")
    if len(d) == 3:
        q = (
            d[["T", "V", "steel", "umax", "pressure", "rotation", "center"]]
            .pct_change()
            .abs()
            .max()
            * 100
        )
        lines.append(
            "\n隣接水準の最大変化率は "
            + "、".join(f"{k} {v:.2f}%" for k, v in q.items())
            + "。局所再分割でピーク位置が変わるため誤差上限とは解釈しない。"
        )
    if (out / "contact.csv").exists():
        ct = pd.read_csv(out / "contact.csv")
        old = pd.read_csv(history / "cycles.csv")
        old["nominal"] = old.id.str.startswith("native").map({True: 100, False: 30})
        old["id"] = old.id.str.split("-").str[-1]
        c = pd.concat([old, ct])
        c = c[c.id.isin(ids)]
        c.to_csv(out / "cycles.csv", index=False)
        lines.append(
            "\n## 独立の摩擦接触検算\n\n面対面ペナルティ20 N/mm³、μ0.3。締結、自重＋常設、前縁1000 N載荷・除荷3回。第3ピーク。接線剛性固定、公称力対指定のため主解析と異なる。"
        )
        section(
            c[c.step == 7].sort_values(["nominal", "id"]),
            [
                "id",
                "nominal",
                "center_z",
                "pressure_MPa",
                "max_gap",
                "relative_tangent_mm",
            ],
            "案|公称 N|中央Z mm|p|離間 mm|相対接線 mm",
        )
    lines.append("""
## 探索と選定

上・下独立に、片脚2〜6本を挿入・削除、穴XYを0.5 mm刻みで移動。輪郭は根元8 mmを残し、左右対称の3次Bスプライン19制御点で局所的なくびれも許した。内部の肉抜きは対象外。簡易探索46,278試行から12案、上部金具単体のひずみエネルギーによる輪郭と穴の更新から3案、根元3本の追加探索から4案を全体解析。曲率半径5 mm未満は今回の自主基準で除外。大域最適性は未証明。

Aの同一条件で旧trimを1とし、小さいほど良い。軸力19%、せん断19%、鋼応力13%、変位12%、回転8%、圧力7%、前上部側板側の最大引張分担率7%、金具質量8%、本数7%。両荷重を均等、初期30%、低下後70%で合算。スコア差は寿命や安全率の差を意味しない。
""")
    rank = pd.read_csv(out / "ranking.csv")
    section(
        rank.merge(f[["id", "upper", "lower"]].drop_duplicates(), on="id").assign(
            status=lambda t: t.radius_ok.map({True: "対象", False: "除外"})
        ),
        ["id", "score", "initial", "retained", "upper", "lower", "status"],
        "案|総合|初期|低下後|上|下|判定",
    )
    lines.append("""
[全候補](library.png) ・ [輪郭検査](inspection.csv) ・ [順位](ranking.csv) ・ [解析値](results.csv) ・ [各締結力](forces.csv) ・ [計算手法と限界](../d428/method.md)

![締結力](forces.png)
![全体解析](fields.png)

木部は直交異方性弾性。主解析は小変形、圧縮接触と引張限定の等価締結、座面せん断上限を反復。鬼目ナットの実ねじ山、木材の割裂、長期の緩みは未検証。疲労値は参考推定。実物の軸力、引抜き、接合回転の校正が必要。
""")
    lines.append("""
## 本数を減らした場合

前縁1000 N、残存30%、メッシュAで比較。QはOより16本少なく、軸力は近いがせん断力と変位が増えた。Cは軽量だが最大軸力が増す。形状と穴位置も変わるため、本数単独の因果効果ではない。
""")
    small = f.query(
        "level=='A' and load=='front1000' and retained==0.3 and id in ['revB','D429O','D429Q','D429C','D429S']"
    )
    section(
        small, ["id", "bolts", "kg", "T", "V", "steel", "umax"], "案|本数|kg|T|V|σ|u"
    )
    lines.append("""
## 再現とデータ

GitHub Actions の [初期12案](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50801873798)、[局所更新3案](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50802292578)、[根元3本の4案](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50803993742)、[Rev.B検算](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50801962184)、[D429O検算](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50804908887)。旧2案はD428保存結果を使用。主解析の実行条件とハッシュは results.csv に収録。

[実装](../../../automation/d429) の compare は取得済みの一時Artifactを照合・集計する。保存済みCSVからの再作図と本文生成にはリポジトリ直下で以下を実行する。

```sh
python -m automation.d429.visual
python -c "from automation.d429.visual import finalists; finalists('D429O')"
python -m automation.d429.report D429O
```
""")
    (out / "README.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    report(sys.argv[1])
