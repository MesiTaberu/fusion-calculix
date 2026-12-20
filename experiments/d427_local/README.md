# D427d 上側金具の形状探索

[元STEP](../../studies/d427d/model.step) の左手前上側1個。P1は単体比較の候補。天板の掘り込みや他の金具は変更していない。[P1.step](P1.step) は元の座標系を保持した単品。製作判断は保留。

![上面の投影と変位比較](screen.png)

オレンジが削る範囲。穴位置と板厚を維持し、水平脚の左右を独立の直線で切る。u=X+320, v=Y+360 として、±v ≤ w± − k±(u−40)。w は18.8〜23.5 mm、k は0.20〜0.42。鋼は210 GPa、ν=0.3、7.85 g/cm³。Z<790の節点を固定し、水平脚の3穴周囲のZ826面に各100 N下向き、合力と一次モーメントを合わせて分配。鉛直変位は荷重重み付き平均の絶対値。粗い比較用の線形解析で、自重・木部・締付け・摩擦・繰返し・切削加工公差は含まない。

|最大要素寸法 mm|元の変位 mm|P1変位 mm|P1の変位増|P99変化|ピーク変化|
|---|---|---|---|---|---|
|5|0.07801|0.07879|1.00%|+0.31%|−0.06%|
|4|0.07773|0.07862|1.14%|+0.59%|−1.52%|
|3.3|0.07918|0.08004|1.09%|+0.74%|+3.21%|

289.82 → 272.20 g。最軽量案0は271.64 gだが3.3 mmで変位+3.11%。P1は0.56 gを戻して変位増を抑える。応力はDAT積分点Misesの非加重統計。固定節点や荷重分配もメッシュに依存し、ピークは未収束。要素はC3D10、寸法探索は辺の中点を直線上に設定。BESOと感度試験は曲面追従の別メッシュ。

## 独立した実験

- [out.csv](out.csv) は基準1、FEMbyGENのTaguchi L9とLHS23、pymoo NSGA-IIの再解析6、細分化8の計47件。FreeCAD GUIは使用していない。ExtraTreesの5分割検証MAEは1.22 g、0.000152 mm、0.078 MPa。3目的を100個体100世代で探索。[予測](predicted.csv) の行順はp0〜p5。P1は再計算結果から選択。
- [BESO](beso.txt) は曲げ部と穴周辺を除いた可変領域の剛性最適化。6更新で可変領域の等価体積9624→8659 mm³。低剛性要素が残り、板厚方向に均一な加工形状は保証されない。P1とは独立。
- [ccx-shape](shape.txt) は水平脚側面の設計節点を感度で移動。2.23では旧OBJECTIVE構文が非互換。2.17のequ出力にEQUATION見出しを追加し、末尾の独立した節点リストを除外。既定の最小化で4更新、目的値−0.082%。拘束の等価性は未検証。応力の改善を裏付ける大きさとは判断しない。
- [既存の全体結果](full.csv) は [D425とA](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50629423113) と [CとD](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50629523222) の取得済み比較。Bは未収録。前縁1000 N・初期締結時、DはCより鋼ピークが低く最大軸力は高い。P1はこの比較に含まれない。次は木部ポケットとの整合を確認して全体接触モデルで再評価する。

## 再現

Linux、Python 3.12。リポジトリ直下から空の作業フォルダを作る。ccx 2.23 と別途 2.17 を用意し、後者のbinディレクトリを CCX217_BIN に指定。下記の外部コードは記載コミットを使用。データ確認だけなら依存関係の導入後に python experiments/d427_local/check.py を実行。

```bash
set -eu
export MODEL="$PWD/studies/d427d/model.step" OPT="$PWD/experiments/d427_local"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg
mkdir -p .femcache
cd "$(mktemp -d .femcache/opt.XXXXXX)"
python -m pip install cadquery==2.7.0 gmsh==5.0.0 numpy==2.3.5 scipy==1.17.0 pymoo==0.6.2 scikit-learn==1.8.0 pandas==2.2.3 matplotlib==3.10.8
get_source() {
  curl -fsSL "https://codeload.github.com/$1/zip/$2" -o "$3.zip"
  unzip -q "$3.zip"
  mv "$3-$2" "$3-HEAD"
}
get_source dadashuseyin/FEMbyGEN 63e6008f70ffb3d51942497b7fdf36b07283d4d4 FEMbyGEN
get_source calculix/beso 5056d301c2675df9ac1af771af4f1cbea642e4ad beso
get_source fandaL/ccx-shape 5f13d4bfe3989c76ff6fbaa568620ee8b4ac2f01 ccx-shape
python "$OPT/search.py"
python "$OPT/plot.py"
python "$OPT/extras.py" beso
PATH="${CCX217_BIN:?}:$PATH" python "$OPT/extras.py" shape
```

探索時の失敗行はNaNとして出力するため、必ずエラーと行数を確認する。今回保存した47件に欠損はない。基準のGit blobは70b2a42a7a55c5770a45018604b416da049e48c4。別形状への自動転用は未対応。
