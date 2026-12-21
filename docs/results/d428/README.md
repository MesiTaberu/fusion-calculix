# D428 ｜ 締結本数と金具輪郭の比較

**最終細分化比較**　残存30%・前縁1000 Nで trim はD427Eに対し最大軸力 -13.95%、せん断力 -18.92%、鋼ピーク -8.22%、最大合成変位 +1.38%。
D427Eの最終2区間での未達項目は pressure。未達項目の差は優劣保留。上側の根元2本への集中が残る。締結本数とコストは増えるため、量産前に実材の引抜きと繰返し後の軸力保持を確認する。

**総合候補は trim**。D427Eを reference と表記。17案を同一の全体モデル条件で比較した。設計順位はAメッシュで統一。細分化による変化は後段に併記。安全性と実寿命は判定保留。
[設計変数・制約・出典・評価式・再現方法](method.md)　[全結果](performance.csv)　[対基準の改善率](improvement.csv)　[全順位](ranking.csv)
![総合候補の寸法](trim-plan.png)

上側の長さを112から106 mmに短縮し、輪郭の中間制御量を22.6から18.6 mmにした trim を選定。上部単体は385.0 → 355.7 g。2.5 mm単体治具で変位+0.18%、99百分位応力+1.36%。全体で margin との総合差は0.3ポイント未満。性能差の実証はできておらず、重量差を主な選定理由とした。上下2本ずつの cost は工数優先の別候補。

## 部門別候補
指標はD427Eを1とし小さいほど有利。耐久性は相対指標。コストは仮想指標。締結本数が同じ場合は総合点を優先。

|部門|案|上/下|指標|改善率|
|---|---|---|---|---|
|総合|[trim](trim-plan.png)|5/3|0.9489|+5.11%|
|剛性|[rotation](rotation-plan.png)|6/6|0.9734|+2.66%|
|耐久指標|[trim](trim-plan.png)|5/3|0.9167|+8.33%|
|軽量|[mass](mass-plan.png)|2/2|0.5851|+41.49%|
|コスト|[cost](cost-plan.png)|2/2|0.6753|+32.47%|
|最少本数|[cost](cost-plan.png)|2/2|0.6667|+33.33%|
|加工誤差|[n6](n6-plan.png)|6/6|0.6990|+30.10%|

重みを±25%変えた2万通りでの首位割合は trim 71.7%、cost 25.8%、mass 2.5%。[重み感度](preferences.csv)。信頼確率ではない。

## 前縁1000 N・平均締結力30%
全ケースに自重と常設100 N。Tは最大軸力、Vは最大せん断力。最大変位は全体の合成値。各列の極値は同じ締結点とは限らない。

|案|本数計|T N|V N|鋼 MPa|変位 mm|鋼 kg|
|---|---|---|---|---|---|---|
|[trim](trim-plan.png)|64|103.8|50.1|53.2|1.413|2.640|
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
|trim|30%|front1000|1.413|0.215|0.432|1.248|
|trim|30%|LC11|0.848|0.138|0.310|0.739|
|trim|100%|front1000|1.380|0.206|0.450|1.217|
|trim|100%|LC11|0.842|0.137|0.325|0.729|

### 右前上部・側板側の分担
前縁1000 N、残存30%。この翼の引張力合計に対する負担割合。全ねじの変動係数で採点した場合と同じ傾向になるとは限らない。

|案|最大1本|穴1＋2|翼内変動係数|滑り mm|
|---|---|---|---|---|
|reference|55.2%|100.0%|0.719|0.072|
|margin|47.9%|91.3%|1.051|0.055|
|trim|48.4%|92.2%|1.068|0.055|
|cost|52.5%|100.0%|0.050|0.052|
|rotation|45.0%|86.3%|1.140|0.078|

trim は根元2本に引張力が集中し、最大1本の負担割合が下がっても翼内変動係数が増えた。根元穴周辺を実測の優先箇所とする。[各翼と荷重の集計](sharing.csv)

![荷重分担](trim-forces.png)
![変位・応力・寿命外挿](trim-fields.png)
寿命図は実験の応力範囲外での外挿。実寿命として使用不可。

## 細分化と接触モデル
Cメッシュ、低下後前縁1000 N。未達はA→B、B→Cの少なくとも一方で変化率が目標超過。

|案|千自由度|T N|V N|鋼 MPa|変位 mm|未達|
|---|---|---|---|---|---|---|
|cost|404|93.9|52.3|57.0|1.525|pressure, center|
|margin|579|102.9|49.7|52.9|1.424|pressure|
|mass|404|98.3|62.4|67.6|1.502|center|
|n6|652|122.0|70.0|54.0|1.335|rotation, center|
|plus|554|122.9|57.5|55.8|1.376|なし|
|reference|513|120.3|62.0|57.9|1.405|なし|
|rotation|665|123.2|63.6|52.3|1.337|rotation, center|
|score|583|121.6|76.9|57.5|1.393|rotation, center|
|trim|567|103.3|50.0|52.6|1.423|rotation, pressure|

![収束](mesh.png)
[収束率](convergence.csv)　[Cの改善率](fine-gain.csv)　[反力・計算時間・メモリ](runs.csv)

**trim と D427E のC比較**　軸力 14.1%減、せん断力 19.3%減、鋼ピーク 9.1%減、全体最大変位 1.3%増。天板鉛直最大 1.402 mm、中央 0.445 mm。SS400の仮定降伏点245 MPaを鋼ピークで割った参考比 4.65。局所治具試験や木部の余裕とは別の指標。
この載荷段階は 12.4 分、ソルバーのピーク 5.00 GiB。全 265 平衡行の最大反力残差 6.07e-05 N、最大モーメント残差 0.0208 N mm。重複した初期状態を含む。

### 追加細分化 D・E
圧力と回転の検証用にDとEを追加。C→DとD→Eの両方で判定。Eの全体・鋼・穴寸法は18/4/1.8 mm。

|案|水準|千自由度|分|GiB|回転 °|圧 MPa|
|---|---|---|---|---|---|---|
|reference|C|513|9.9|4.46|0.2141|1.2334|
|reference|D|600|13.6|5.37|0.2135|1.1693|
|reference|E|731|16.1|7.20|0.2134|1.2239|
|trim|C|567|12.4|5.00|0.2164|1.2663|
|trim|D|662|11.5|6.23|0.2161|1.2130|
|trim|E|816|15.7|8.43|0.2162|1.2597|

|指標・絶対値|D427E・E|trim・E|増減|C→D|D→E|trim収束|
|---|---|---|---|---|---|---|
|umax|1.4048|1.4242|+1.38%|-0.06%|+0.15%|達成|
|rotation|0.2134|0.2162|+1.32%|-0.16%|+0.05%|達成|
|T|120.1359|103.3772|-13.95%|-0.25%|+0.28%|達成|
|V|61.9315|50.2127|-18.92%|+0.35%|+0.04%|達成|
|steel|58.3390|53.5434|-8.22%|+3.92%|-2.13%|達成|
|pressure|1.2239|1.2597|+2.92%|-4.21%|+3.85%|達成|
|center|0.4390|0.4458|+1.53%|-0.04%|+0.13%|達成|

umax は全体最大変位、center は天板中央鉛直変位、rotation は接合部回転。T は軸力、V はせん断力、steel は鋼ピーク、pressure は接触圧。未達の指標は判定保留。

### 面対面摩擦接触の3回目
前縁1000 N時の天板中央変位の絶対値、最大接触圧、鋼Goodman振幅。列は公称100 N / 30 N。主解析の平均残存率制御と異なる。

|案|中央 mm|圧 MPa|振幅 MPa|
|---|---|---|---|
|trim|0.4238 / 0.4233|1.1536 / 1.1675|23.5706 / 23.4979|
|margin|0.4242 / 0.4237|1.1546 / 1.1689|23.6827 / 23.6255|
|cost|0.4283 / 0.4275|1.1954 / 1.2022|18.7009 / 19.2583|
|mass|0.4299 / 0.4291|1.1044 / 1.1186|25.5974 / 25.6849|
|reference|0.4152 / 0.4156|1.1179 / 1.1316|27.8209 / 27.2675|
|plus|0.4154 / 0.4153|1.1146 / 1.1283|28.2040 / 27.7953|
|score|0.4101 / —|0.8725 / —|29.5044 / —|
|n6|0.4106 / 0.4111|0.8710 / 0.9092|29.5617 / 29.2961|
|rotation|0.4058 / 0.4059|0.9219 / 0.9534|28.1593 / 28.2386|

[接触履歴](cycles.csv)　[長期仮定の損傷指標](spectrum.csv)
### 10年想定のシナリオ
常設荷重下の中央たわみと別計算の初期締結時スペクトルによる参考損傷値。実寿命、鬼目ナット耐力、累積緩みは定量判定不能。

|案|10年中央 mm|鋼 D|ボルト D|
|---|---|---|---|
|cost|0.0984|2.1e-10|0.00041|
|margin|0.0969|1.8e-10|4.1e-05|
|mass|0.0978|4.8e-10|0.00016|
|n6|0.0930|2.7e-10|0.0001|
|plus|0.0937|3.5e-10|7.8e-05|
|reference|0.0937|3.4e-10|0.00011|
|rotation|0.0919|1.9e-10|8.9e-05|
|score|0.0933|2.9e-10|0.0001|
|trim|0.0967|1.8e-10|4.1e-05|

## 探索と形状感度
![探索](search.png)
[一次パレート](pareto.csv)　[FEMの3指標パレート](pareto-fem.csv)　[感度](sensitivity.csv)　[探索履歴](methods.csv)　[局所形状](margin-trim.csv)

## 図面・解析条件
DXFは上・下各金具の片翼平面。折り曲げ加工前の展開図ではない。分担図の番号は各翼の図面と一致。単体CSVにはBESOの各反復を含む。

|案|3D|DXF|条件|図|局所|
|---|---|---|---|---|---|
|[trim](trim-plan.png)|[STEP](../../../trials/trim/model.step)|[上](../../../trials/trim/Upper.dxf) [下](../../../trials/trim/Lower.dxf)|[YAML](../../../trials/trim/conditions.yaml)|[分担](trim-forces.png) [分布](trim-fields.png)|[単体](trim-local.csv)|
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

[解析元とハッシュ](sources.csv)　[反復履歴](iterations.csv)

## Actions
[50632822454](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50632822454)　[50633233114](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633233114)　[50633592960](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633592960)　[50633990352](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50633990352)　[50735572123](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50735572123)　[50735572127](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50735572127)　[50735252865](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50735252865)　[50735325935](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50735325935)　[50735596926](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50735596926)　[50741072502](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50741072502)
