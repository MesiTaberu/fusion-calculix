# D428 ｜ 締結本数と金具輪郭の比較

**総合候補は margin**。D427Eを reference と表記。16案を同一の全体モデル条件で比較した。設計順位はAメッシュで統一。細分化による変化は後段に併記。安全性と実寿命は判定保留。
[設計変数・制約・出典・評価式・再現方法](method.md)　[全結果](performance.csv)　[対基準の改善率](improvement.csv)　[全順位](ranking.csv)
![総合候補の寸法](margin-plan.png)

## 部門別候補
指標はD427Eを1とし小さいほど有利。耐久性は相対指標。コストは仮想指標。締結本数が同じ場合は総合点を優先。

|部門|案|上/下|指標|改善率|
|---|---|---|---|---|
|総合|[margin](margin-plan.png)|5/3|0.9516|+4.84%|
|剛性|[rotation](rotation-plan.png)|6/6|0.9734|+2.66%|
|耐久指標|[margin](margin-plan.png)|5/3|0.9181|+8.19%|
|軽量|[mass](mass-plan.png)|2/2|0.5851|+41.49%|
|コスト|[cost](cost-plan.png)|2/2|0.6753|+32.47%|
|最少本数|[cost](cost-plan.png)|2/2|0.6667|+33.33%|
|加工誤差|[n6](n6-plan.png)|6/6|0.6990|+30.10%|

重みを±25%変えた2万通りでの首位割合は margin 61.7%、cost 34.0%、mass 4.4%。[重み感度](preferences.csv)。信頼確率ではない。

## 前縁1000 N・平均締結力30%
全ケースに自重と常設100 N。Tは最大軸力、Vは最大せん断力。最大変位は全体の合成値。各列の極値は同じ締結点とは限らない。

|案|本数計|T N|V N|鋼 MPa|変位 mm|鋼 kg|
|---|---|---|---|---|---|---|
|[margin](margin-plan.png)|64|103.0|49.8|53.4|1.414|2.757|
|[cost](cost-plan.png)|32|94.7|52.1|59.4|1.515|1.679|
|[mass](mass-plan.png)|32|99.7|62.0|67.1|1.488|1.651|
|[position](position-plan.png)|48|118.7|61.3|56.2|1.395|2.821|
|[reference](reference-plan.png)|48|120.5|61.7|57.5|1.391|2.821|
|[minus](minus-plan.png)|32|111.0|66.3|62.3|1.468|2.859|
|[plus](plus-plan.png)|64|123.2|57.2|55.3|1.363|2.783|
|[n3](n3-plan.png)|48|116.9|74.2|55.7|1.362|3.033|
|[profile](profile-plan.png)|48|121.3|66.5|51.9|1.375|4.331|
|[n4](n4-plan.png)|64|121.8|65.4|52.7|1.341|3.088|
|[score](score-plan.png)|64|121.2|76.3|56.7|1.382|3.167|
|[n2](n2-plan.png)|32|118.9|79.8|58.8|1.382|3.215|
|[n5](n5-plan.png)|80|124.9|66.6|54.5|1.336|2.962|
|[n6](n6-plan.png)|96|121.7|69.9|53.2|1.327|3.279|
|[rotation](rotation-plan.png)|96|123.4|63.5|52.2|1.327|3.473|
|[fatigue](fatigue-plan.png)|96|121.0|65.3|52.2|1.333|4.267|

### 穴数と変更箇所の切り分け
n2〜n6は上下同本数で形状も調整した案。minus は先端穴を削除、plus は中間穴を追加。既存穴を保持。position は穴位置のみ、profile は輪郭のみ。

|案|本数計|T N|V N|鋼 MPa|変位 mm|鋼 kg|
|---|---|---|---|---|---|---|
|[reference](reference-plan.png)|48|120.5|61.7|57.5|1.391|2.821|
|[minus](minus-plan.png)|32|111.0|66.3|62.3|1.468|2.859|
|[plus](plus-plan.png)|64|123.2|57.2|55.3|1.363|2.783|
|[position](position-plan.png)|48|118.7|61.3|56.2|1.395|2.821|
|[profile](profile-plan.png)|48|121.3|66.5|51.9|1.375|4.331|

[穴数別](counts.csv)　[単独変更](ablation.csv)　[幾何検査](geometry.csv)

## 総合候補とD427Eの全体応答
最大変位・回転角・木部応力比も併記。木部は方向別の参考強度がある成分のみ。

|案|残存|条件|変位 mm|回転 °|木部比|面圧 MPa|
|---|---|---|---|---|---|---|
|reference|30%|front1000|1.391|0.212|0.448|1.233|
|reference|30%|LC11|0.832|0.133|0.323|0.727|
|reference|100%|front1000|1.350|0.197|0.507|1.190|
|reference|100%|LC11|0.824|0.130|0.375|0.713|
|margin|30%|front1000|1.414|0.216|0.434|1.249|
|margin|30%|LC11|0.849|0.139|0.312|0.739|
|margin|100%|front1000|1.381|0.206|0.454|1.218|
|margin|100%|LC11|0.843|0.137|0.327|0.730|

![荷重分担](margin-forces.png)
![変位・応力・寿命外挿](margin-fields.png)
寿命図は実験の応力範囲外での外挿。実寿命として使用不可。

## 細分化と接触モデル
Cメッシュ、低下後前縁1000 N。未達はA→B、B→Cの少なくとも一方で変化率が目標超過。

|案|千自由度|T N|V N|鋼 MPa|変位 mm|未達|
|---|---|---|---|---|---|---|
|plus|554|122.9|57.5|55.8|1.376|なし|
|reference|513|120.3|62.0|57.9|1.405|なし|
|score|583|121.6|76.9|57.5|1.393|rotation, center|

![収束](mesh.png)
[収束率](convergence.csv)　[Cの改善率](fine-gain.csv)　[反力・計算時間・メモリ](runs.csv)

### 面対面摩擦接触の3回目
前縁1000 N時の天板中央変位の絶対値、最大接触圧、鋼Goodman振幅。列は公称100 N / 30 N。主解析の平均残存率制御と異なる。

|案|中央 mm|圧 MPa|振幅 MPa|
|---|---|---|---|
|plus|0.4154 / —|1.1146 / —|28.2040 / —|
|score|0.4101 / —|0.8725 / —|29.5044 / —|

[接触履歴](cycles.csv)　[長期仮定の損傷指標](spectrum.csv)
### 10年想定のシナリオ
常設荷重下の中央たわみと別計算の初期締結時スペクトルによる参考損傷値。実寿命、鬼目ナット耐力、累積緩みは定量判定不能。

|案|10年中央 mm|鋼 D|ボルト D|
|---|---|---|---|
|plus|0.0937|3.5e-10|7.8e-05|
|reference|0.0937|3.4e-10|0.00011|
|score|0.0933|2.9e-10|0.0001|

## 探索と形状感度
![探索](search.png)
[一次パレート](pareto.csv)　[FEMの3指標パレート](pareto-fem.csv)　[感度](sensitivity.csv)　[探索履歴](methods.csv)　[局所形状](margin-trim.csv)

## 図面・解析条件
DXFは上・下各金具の片翼平面。折り曲げ加工前の展開図ではない。分担図の番号は各翼の図面と一致。単体CSVにはBESOの各反復を含む。

|案|3D|DXF|条件|図|局所|
|---|---|---|---|---|---|
|[margin](margin-plan.png)|[STEP](../../../trials/margin/model.step)|[上](../../../trials/margin/Upper.dxf) [下](../../../trials/margin/Lower.dxf)|[YAML](../../../trials/margin/conditions.yaml)|[分担](margin-forces.png) [分布](margin-fields.png)|[単体](margin-local.csv)|
|[cost](cost-plan.png)|[STEP](../../../trials/cost/model.step)|[上](../../../trials/cost/Upper.dxf) [下](../../../trials/cost/Lower.dxf)|[YAML](../../../trials/cost/conditions.yaml)|[分担](cost-forces.png) [分布](cost-fields.png)|[単体](cost-local.csv)|
|[mass](mass-plan.png)|[STEP](../../../trials/mass/model.step)|[上](../../../trials/mass/Upper.dxf) [下](../../../trials/mass/Lower.dxf)|[YAML](../../../trials/mass/conditions.yaml)|[分担](mass-forces.png) [分布](mass-fields.png)|[単体](mass-local.csv)|
|[position](position-plan.png)|[STEP](../../../trials/position/model.step)|[上](../../../trials/position/Upper.dxf) [下](../../../trials/position/Lower.dxf)|[YAML](../../../trials/position/conditions.yaml)|[分担](position-forces.png) [分布](position-fields.png)|[単体](position-local.csv)|
|[reference](reference-plan.png)|[STEP](../../../trials/reference/model.step)|[上](../../../trials/reference/Upper.dxf) [下](../../../trials/reference/Lower.dxf)|[YAML](../../../trials/reference/conditions.yaml)|[分担](reference-forces.png) [分布](reference-fields.png)|[単体](reference-local.csv)|
|[minus](minus-plan.png)|[STEP](../../../trials/minus/model.step)|[上](../../../trials/minus/Upper.dxf) [下](../../../trials/minus/Lower.dxf)|[YAML](../../../trials/minus/conditions.yaml)|[分担](minus-forces.png) [分布](minus-fields.png)|[単体](minus-local.csv)|
|[plus](plus-plan.png)|[STEP](../../../trials/plus/model.step)|[上](../../../trials/plus/Upper.dxf) [下](../../../trials/plus/Lower.dxf)|[YAML](../../../trials/plus/conditions.yaml)|[分担](plus-forces.png) [分布](plus-fields.png)|[単体](plus-local.csv)|
|[n3](n3-plan.png)|[STEP](../../../trials/n3/model.step)|[上](../../../trials/n3/Upper.dxf) [下](../../../trials/n3/Lower.dxf)|[YAML](../../../trials/n3/conditions.yaml)|[分担](n3-forces.png) [分布](n3-fields.png)|[単体](n3-local.csv)|
|[profile](profile-plan.png)|[STEP](../../../trials/profile/model.step)|[上](../../../trials/profile/Upper.dxf) [下](../../../trials/profile/Lower.dxf)|[YAML](../../../trials/profile/conditions.yaml)|[分担](profile-forces.png) [分布](profile-fields.png)|[単体](profile-local.csv)|
|[n4](n4-plan.png)|[STEP](../../../trials/n4/model.step)|[上](../../../trials/n4/Upper.dxf) [下](../../../trials/n4/Lower.dxf)|[YAML](../../../trials/n4/conditions.yaml)|[分担](n4-forces.png) [分布](n4-fields.png)|[単体](n4-local.csv)|
|[score](score-plan.png)|[STEP](../../../trials/score/model.step)|[上](../../../trials/score/Upper.dxf) [下](../../../trials/score/Lower.dxf)|[YAML](../../../trials/score/conditions.yaml)|[分担](score-forces.png) [分布](score-fields.png)|[単体](score-local.csv)|
|[n2](n2-plan.png)|[STEP](../../../trials/n2/model.step)|[上](../../../trials/n2/Upper.dxf) [下](../../../trials/n2/Lower.dxf)|[YAML](../../../trials/n2/conditions.yaml)|[分担](n2-forces.png) [分布](n2-fields.png)|[単体](n2-local.csv)|
|[n5](n5-plan.png)|[STEP](../../../trials/n5/model.step)|[上](../../../trials/n5/Upper.dxf) [下](../../../trials/n5/Lower.dxf)|[YAML](../../../trials/n5/conditions.yaml)|[分担](n5-forces.png) [分布](n5-fields.png)|[単体](n5-local.csv)|
|[n6](n6-plan.png)|[STEP](../../../trials/n6/model.step)|[上](../../../trials/n6/Upper.dxf) [下](../../../trials/n6/Lower.dxf)|[YAML](../../../trials/n6/conditions.yaml)|[分担](n6-forces.png) [分布](n6-fields.png)|[単体](n6-local.csv)|
|[rotation](rotation-plan.png)|[STEP](../../../trials/rotation/model.step)|[上](../../../trials/rotation/Upper.dxf) [下](../../../trials/rotation/Lower.dxf)|[YAML](../../../trials/rotation/conditions.yaml)|[分担](rotation-forces.png) [分布](rotation-fields.png)|[単体](rotation-local.csv)|
|[fatigue](fatigue-plan.png)|[STEP](../../../trials/fatigue/model.step)|[上](../../../trials/fatigue/Upper.dxf) [下](../../../trials/fatigue/Lower.dxf)|[YAML](../../../trials/fatigue/conditions.yaml)|[分担](fatigue-forces.png) [分布](fatigue-fields.png)|[単体](fatigue-local.csv)|

## Actions
[50632822454](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50632822454)　[50633233114](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633233114)　[50633592960](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633592960)　[50633990352](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633990352)
