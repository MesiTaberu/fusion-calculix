"""Collect the nominal D4 runs after scripts.d4_vv, d4_control, d4_check and d4_map."""

from pathlib import Path
import pandas as pd
import numpy as np
import shutil

out = Path("results/D4_VV")
df = pd.read_csv(out / "detail.csv")
old = pd.read_csv("results/diamond/D4/medium.csv").assign(mesh="old")
ctrl = pd.read_csv(out / "control.csv").assign(mesh="control")
data = pd.concat([old, ctrl, df], ignore_index=True)
data.to_csv(out / "comparison.csv", index=False)
forces = []
contacts = []
for r in df.itertuples():
    f = Path(".femcache/jobs") / r.job / "results/fine/joint" / r.case
    t = pd.read_csv(f / "fasteners.csv").merge(
        pd.read_csv(f / "slots.csv"), on=["label", "row"], validate="1:1"
    )
    assert len(t) == 48 and np.isclose(t.axial.max(), r.pull_N)
    forces.append(t.assign(mesh=r.mesh, case=r.case))
    cp = pd.read_csv(f / "contact.csv")
    for label, grp in cp.groupby("label"):
        contacts.append(
            dict(
                mesh=r.mesh,
                case=r.case,
                face=label,
                area_mm2=grp.loc[grp.pressure > 0, "area"].sum(),
                normal_N=grp.area @ grp.pressure,
                peak_MPa=grp.pressure.max(),
                opening_mm=max(grp.gap.max(), 0),
            )
        )
    shutil.copyfile(f / "active.csv", out / f"{r.mesh}_{r.case}_iterations.csv")
pd.concat(forces).to_csv(out / "screws.csv", index=False)
pd.DataFrame(contacts).to_csv(out / "patches.csv", index=False)
s = [
    "# D4 金具の詳細形状による再解析",
    "",
    "SS400相当 t6、最大幅48、脚長75 mm。上80°、下100°。曲げ内R6、外R12。皿穴は入口径10、90°、深さ2.25、残り3.75 mm。貫通径5.5、木下穴径3.2、深さ16 mm。各脚の穴は仮想頂点から16 mmで幅方向±12 mm、65 mmで中央。計48本。",
    "",
    "自重を含む。底板下面の並進3方向固定。LC04は中央1000 N、LC11は全面400 Nと手前中央500 N、LC05は右手前1000 N。部分荷重は直径100 mm。LC05は固定時の参考値で、実際の転倒や浮き上がりを評価していない。",
    "",
    "old は既往の簡略形状。control は穴なし・角曲げのまま木20、鋼4 mm指定で再計算。詳細形状のAは木24、鋼6、穴2.5、Bは20、4、1.8、Cは20、4、1.2 mm指定。CはLC11の局所細分化。Bとcontrolの差には穴・R・木部加工・局所メッシュの変更を含む。",
    "",
    "## 結果",
    "",
    "天板鉛直は上面節点の絶対最大、合成は全体最大。回転は金具近傍60 mmの木板間の相対回転推定。応力は積分点ミーゼス最大。引抜とせん断は各々の最大。",
    "",
    "|荷重|モデル|自由度|天板鉛直 mm|合成 mm|回転 °|鋼 MPa|引抜 N|せん断 N|秒|",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for r in data.sort_values("case", kind="stable").itertuples():
    s.append(
        f"|{r.case}|{r.mesh}|{r.dof}|{r.uz_abs:.4f}|{r.max_norm:.4f}|{r.rotation_deg:.4f}|{r.steel_ip_vm:.2f}|{r.pull_N:.2f}|{r.shear_N:.2f}|{r.seconds:.0f}|"
    )
s += [
    "",
    "## 局所応力 MPa",
    "",
    "穴軸から7 mm以内の鋼を深さ2.25 mmで皿側と貫通側に区分。曲げは両接線間。P99は鋼全体の体積加重99パーセンタイル。座面圧力とは異なる。",
    "",
    "|荷重|モデル|皿側|貫通側|曲げ|P99|最大位置|",
    "|---|---|---:|---:|---:|---:|---|",
]
for r in df.itertuples():
    s.append(
        f"|{r.case}|{r.mesh}|{r.sink_vm:.2f}|{r.bore_vm:.2f}|{r.bend_vm:.2f}|{r.all_p99:.2f}|{r.all_part} ({r.all_xyz})|"
    )
s += [
    "",
    "## 離散化の確認",
    "",
    "各段階の直前水準からの相対変化。Cは穴近傍を重点的に細分化しており、系統的な一様細分化を前提とするGCIは算出していない。",
    "",
]
for case, g in df.groupby("case"):
    for i in range(1, len(g)):
        b, a = g.iloc[i], g.iloc[i - 1]
        vals = "、".join(
            f"{label} {(b[k]/a[k]-1)*100:+.2f}%"
            for label, k in [
                ("天板鉛直", "uz_abs"),
                ("鋼ピーク", "steel_ip_vm"),
                ("鋼P99", "all_p99"),
                ("曲げ", "bend_vm"),
                ("引抜", "pull_N"),
            ]
        )
        s.append(f"- {case} {a.mesh} → {b.mesh}　{vals}")
s += [
    "",
    f"詳細各ケースの最大残差は反力 {df.force_error.max():.3g} N、モーメント {df.moment_error.max():.3g} N·mm。実際の節点荷重を基準に集計。指定中心との最大ずれ {df.center_error.max():.3f} mm。最小SICN {df.min_sicn.min():.4f}、最小ヤコビアン {df.min_jacobian.min():.4f}、CAD質量との差は最大 {df.mass_error_pct.abs().max():.3f}%。",
    "",
    "## 解釈の制約",
    "",
    "CalculiX 2.24、C3D10直線辺、木材は直交異方性、鋼は線形弾性。木板と金具の平面部および木板間は圧縮のみのばね20 N/mm³。曲げ外周と掘り込み側壁の接触、摩擦、締付けは未考慮。ネジはJ1分配ばねで軸2000、せん断1000 N/mm、分配半径パラメータ4.5 mm。頭の円錐面は自由面。実ネジの座面支圧、割裂、疲労、残留変形や着座安全性は未評価。ピーク応力はこれらの仮定に依存する。",
    "",
    "図はBの最大応力金具の積分点を投影。高応力点を前面に置き、色は40 MPaで飽和。",
]
for img in sorted(out.glob("LC*.png")):
    s += ["", f"![{img.stem}]({img.name})"]
(out / "report.md").write_text("\n".join(s), encoding="utf8")
