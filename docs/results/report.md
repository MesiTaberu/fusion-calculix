# StandFEM 解析結果
2026-12-18T03:40:07.440259+00:00 UTC · local · local · CalculiX This is Version 2.24
底面 Z=150 mm、並進全固定。自重込み。78 ケース、今回 38.4 秒、ccx 最大記録 450.9 MiB。
## モデルと計算規模

|モデル / 材料 / 分割 / 接合|節点|要素|自由度（拘束前）|kg|重心 mm|計算秒|MiB|
|---|---:|---:|---:|---:|---|---:|---:|
|v02/isotropic/fine/fixed/base|35384|18406|106152|20.812|0.00, -225.00, 596.19|21.2|431.6|
|v02/orthotropic/fine/fixed/base|35384|18406|106152|20.812|0.00, -225.00, 596.19|20.6|430.8|
|v03/isotropic/fine/fixed/base|36718|19266|110154|21.457|0.00, -225.00, 551.16|21.2|449.9|
|v03/orthotropic/fine/fixed/base|36718|19266|110154|21.457|0.00, -225.00, 551.16|22.2|450.9|
|v03/orthotropic/fine/joint/base|39474|19266|118422|21.457|0.00, -225.00, 551.16|16.9|421.2|
|v02/isotropic/fine/joint/base|37948|18406|113844|20.812|0.00, -225.00, 596.19|16.0|396.8|
|v02/orthotropic/fine/joint/base|37948|18406|113844|20.812|0.00, -225.00, 596.19|15.5|400.4|
|v03/transverse/fine/fixed/base|36718|19266|110154|21.457|0.00, -225.00, 551.16|21.4|449.5|
|v03/orthotropic/coarse/fixed/base|11726|6178|35178|21.438|0.00, -225.00, 551.44|1.1|116.4|
|v03/orthotropic/coarse/joint/base|13250|6178|39750|21.438|0.00, -225.00, 551.44|6.8|127.6|
|v03/orthotropic/medium/fixed/base|19242|10048|57726|21.455|0.00, -225.00, 551.13|1.9|203.3|
|v03/orthotropic/medium/joint/base|21018|10048|63054|21.455|0.00, -225.00, 551.13|10.8|212.6|
|v03/orthotropic/coarse/joint/E_0.7|13250|6178|39750|21.438|0.00, -225.00, 551.44|8.0|126.5|
|v03/orthotropic/coarse/joint/E_1.3|13250|6178|39750|21.438|0.00, -225.00, 551.44|6.7|122.4|
|v03/orthotropic/coarse/joint/screw_0.5|13250|6178|39750|21.438|0.00, -225.00, 551.44|8.0|123.2|
|v03/orthotropic/coarse/joint/screw_2.0|13250|6178|39750|21.438|0.00, -225.00, 551.44|6.6|125.9|
|v03/orthotropic/coarse/joint/contact_10|13250|6178|39750|21.438|0.00, -225.00, 551.44|9.8|124.5|
|v03/orthotropic/coarse/joint/contact_50|13250|6178|39750|21.438|0.00, -225.00, 551.44|6.9|121.3|
|v03/orthotropic/coarse/joint/contact_100|13250|6178|39750|21.438|0.00, -225.00, 551.44|8.0|123.9|
|v03/orthotropic/coarse/joint/gap_0.2|13250|6178|39750|21.438|0.00, -225.00, 551.44|8.9|112.9|
|v03/orthotropic/coarse/joint/gap_0.5|13250|6178|39750|21.438|0.00, -225.00, 551.44|1.5|112.9|
|v03/orthotropic/coarse/joint/rt_True|13250|6178|39750|21.438|0.00, -225.00, 551.44|8.0|125.2|
|v03/orthotropic/fine/fixed/base|36718|19266|110154|21.457|0.00, -225.00, 551.16|12.6|435.8|
|v03/orthotropic/fine/joint/base|39474|19266|118422|21.457|0.00, -225.00, 551.16|31.4|391.5|
|v03/isotropic/fine/joint/base|39474|19266|118422|21.457|0.00, -225.00, 551.16|21.0|439.8|

計算秒は初回計算時の代表ジョブ。接合詳細のメモリは最終反復の値。
## 荷重別判定
全ケースでソルバー正常終了。数値検証と設計判定を区別した。通常使用は LC02・03 と仮定。ねじ耐力は全件 NOT EVALUATED のため暫定適合は WARNING。降伏後の応力と変形量は線形外挿。

|モデル|荷重|合成 mm|鉛直|水平|中央Z|回転 °|鋼 MPa|安全率|引抜 N|せん断 N|圧 MPa|残差 N|残差 Nmm|反復|検証|設計|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
|v02/isotropic/fine/fixed/base|LC01|0.012525|0.012525|0.00776|-0.011398|0.00083798|0.47682|513.82|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.9784e-06|0.00096898|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC02|0.066576|0.066576|0.035165|-0.060433|0.0031686|1.9497|125.66|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.0734e-05|0.0091858|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC03|0.17702|0.17613|0.071739|-0.09876|0.0057986|6.0264|40.655|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.748e-06|0.004599|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC04|0.19421|0.19421|0.096942|-0.19381|0.0080989|5.3037|46.194|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.4193e-05|0.0039078|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC05|0.56822|0.17435|0.55615|-0.075626|0.025332|15.344|15.967|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|7.306e-05|0.026054|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC06|1.9338|0.35852|1.9102|-0.012915|0.057574|36.502|6.712|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|0.00014386|0.040689|NOT EVALUATED|PASS|WARNING|
|v02/isotropic/fine/fixed/base|LC07|0.045495|0.030309|0.034503|-0.011665|0.0029586|4.277|57.284|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.5118e-05|0.011538|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC01|0.014225|0.014225|0.0090185|-0.013025|0.0011716|0.41447|591.12|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.7288e-06|0.00094431|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC02|0.07502|0.07502|0.036769|-0.068347|0.0043821|2.1702|112.89|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|5.6376e-06|0.0011375|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC03|0.30394|0.30065|0.10424|-0.096921|0.015387|7.9418|30.85|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.2709e-05|0.0070033|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC04|0.2599|0.2599|0.092604|-0.2599|0.013257|6.7361|36.371|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.1977e-05|0.0024642|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC05|0.91709|0.29711|0.89839|-0.078208|0.051632|20.83|11.762|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|4.8576e-05|0.021342|NOT EVALUATED|PASS|WARNING|
|v02/orthotropic/fine/fixed/base|LC06|3.0437|0.58377|3.005|-0.015538|0.13275|51.985|4.7129|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|0.0001608|0.040198|NOT EVALUATED|PASS|FAIL|
|v02/orthotropic/fine/fixed/base|LC07|0.094443|0.053425|0.082285|-0.013685|0.003184|5.2405|46.751|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.604e-05|0.01291|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC01|0.013134|0.013134|0.0063003|-0.011916|0.0004797|0.41596|589|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.4643e-06|0.00092122|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC02|0.085939|0.085939|0.035907|-0.077804|0.0037889|3.1805|77.032|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|5.706e-05|0.013828|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC03|0.27489|0.27451|0.079288|-0.13899|0.010763|10.17|24.089|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.5725e-05|0.0098169|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC04|0.28607|0.28607|0.10714|-0.28551|0.012284|9.4048|26.051|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.4618e-05|0.0059251|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC05|0.31394|0.1842|0.30207|-0.089482|0.015341|19.907|12.307|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.6725e-05|0.012644|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC06|1.1113|0.21015|1.0979|-0.012981|0.023516|22.006|11.133|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|9.4327e-05|0.030553|NOT EVALUATED|PASS|WARNING|
|v03/isotropic/fine/fixed/base|LC07|0.035913|0.028373|0.02284|-0.011707|0.0011288|2.3419|104.62|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.4131e-05|0.0080645|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC01|0.016058|0.016058|0.0072832|-0.014688|0.0010295|0.52341|468.09|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.87e-06|0.00053647|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC02|0.10478|0.10478|0.038154|-0.095515|0.00843|4.2003|58.33|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|7.0097e-06|0.0017347|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC03|0.49698|0.49492|0.11864|-0.14357|0.02961|15.774|15.532|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|5.8556e-06|0.0040781|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC04|0.42681|0.42681|0.10543|-0.42602|0.025494|13.29|18.435|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.4738e-05|0.0035615|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC05|0.55821|0.342|0.4977|-0.10002|0.043407|27.512|8.9052|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.292e-05|0.0018601|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC06|1.7426|0.34046|1.72|-0.016937|0.063729|32.778|7.4745|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.8423e-05|0.014387|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC07|0.073261|0.050118|0.058819|-0.014099|0.0019781|3.34|73.353|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.4295e-05|0.0037819|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/joint/base|LC01|0.024398|0.024396|0.0086808|-0.022287|0.0050235|0.43839|558.87|4.3609|1.653|0.020145|3.0688e-06|0.00064475|4|PASS|WARNING|
|v03/orthotropic/fine/joint/base|LC02|0.16371|0.16371|0.043486|-0.14878|0.038321|2.7594|88.788|21.02|6.8075|0.12645|3.3475e-06|0.0015263|5|PASS|WARNING|
|v03/orthotropic/fine/joint/base|LC03|0.70481|0.699|0.14586|-0.22709|0.11716|8.8843|27.577|48.865|13.629|0.5732|1.1645e-05|0.0041319|6|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC04|0.59845|0.59845|0.11352|-0.5974|0.11811|8.9788|27.287|51.066|14.283|0.37251|3.8137e-05|0.0070323|6|PASS|WARNING|
|v03/orthotropic/fine/joint/base|LC05|9.8249|2.2621|9.6375|0.11495|0.84444|99.275|2.4679|259.89|142.73|2.8855|3.7141e-05|0.0083589|8|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC06|43.753|10.064|42.767|1.5938|3.8485|448.85|0.54584|1164.3|648.6|12.662|0.00014349|0.032081|8|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC07|1.7252|0.64897|1.6001|0.2329|0.023888|55.345|4.4268|293.04|154.93|2.0396|9.6187e-06|0.004278|8|PASS|WARNING|
|v02/isotropic/fine/joint/base|LC02|0.086977|0.086949|0.034914|-0.079073|0.016375|2.1097|116.13|19.423|7.4537|0.09909|2.9149e-05|0.01049|4|PASS|WARNING|
|v02/isotropic/fine/joint/base|LC03|0.23721|0.23152|0.094322|-0.12309|0.037558|3.8146|64.227|39.475|14.74|0.32268|1.5638e-05|0.0061738|6|PASS|WARNING|
|v02/isotropic/fine/joint/base|LC04|0.24471|0.24467|0.081177|-0.24263|0.049666|4.1313|59.304|43.511|15.536|0.23059|1.8463e-05|0.0079784|4|PASS|WARNING|
|v02/orthotropic/fine/joint/base|LC02|0.093661|0.093631|0.040822|-0.085537|0.016862|2.3489|104.3|19.048|7.6394|0.09076|1.2469e-05|0.0035193|4|PASS|WARNING|
|v02/orthotropic/fine/joint/base|LC04|0.30515|0.30512|0.10377|-0.30512|0.049052|4.0346|60.725|42.298|15.883|0.24154|1.2923e-05|0.0069746|5|PASS|WARNING|
|v02/orthotropic/fine/joint/base|LC05|13.938|3.1069|13.675|0.2694|1.2095|117.34|2.0879|312.48|165.69|3.6105|9.584e-05|0.046001|8|PASS|FAIL|
|v02/orthotropic/fine/joint/base|LC06|58.653|12.878|57.517|1.9106|5.1696|511.99|0.47853|1329.6|706.37|14.973|0.00012128|0.085876|7|PASS|FAIL|
|v02/orthotropic/fine/joint/base|LC07|1.8419|0.6809|1.7148|0.23124|0.031735|63.237|3.8743|306.19|159.38|2.1178|3.5835e-05|0.013466|7|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC01|0.015351|0.015351|0.0069873|-0.014249|0.0008996|0.48476|505.41|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.8035e-06|0.00078611|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC02|0.10048|0.10048|0.037296|-0.092938|0.0073029|3.8641|63.404|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.8039e-05|0.005455|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC03|0.49137|0.48948|0.11935|-0.13245|0.02578|14.945|16.393|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|8.5093e-06|0.0020985|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC04|0.43854|0.43854|0.10951|-0.43667|0.021632|12.465|19.655|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|4.1874e-06|0.002899|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC05|0.51059|0.32998|0.45464|-0.092134|0.037158|26.06|9.4014|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.5035e-05|0.0043121|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC06|1.57|0.30455|1.5498|-0.016186|0.050158|29.39|8.3362|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|0.0001074|0.032489|NOT EVALUATED|PASS|WARNING|
|v03/transverse/fine/fixed/base|LC07|0.064149|0.045|0.052518|-0.013601|0.0019251|3.1598|77.536|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.3234e-05|0.0078937|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/coarse/fixed/base|LC04|0.41762|0.41762|0.10665|-0.41716|0.023391|12.134|20.192|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.1281e-05|0.0026485|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/coarse/joint/base|LC04|0.58767|0.58766|0.11305|-0.58697|0.11802|8.8105|27.808|49.182|13.902|0.36076|1.4492e-05|0.0038925|5|PASS|WARNING|
|v03/orthotropic/medium/fixed/base|LC04|0.42363|0.42363|0.10537|-0.42287|0.024385|11.985|20.443|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.2104e-05|0.0036528|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/medium/joint/base|LC04|0.59054|0.59053|0.11427|-0.58961|0.11739|8.9187|27.47|49.21|13.963|0.27729|2.9882e-05|0.0093313|5|PASS|WARNING|
|v03/orthotropic/coarse/joint/E_0.7|LC04|0.82609|0.82608|0.14591|-0.82509|0.16371|12.297|19.923|56.128|15.207|0.37722|1.1908e-05|0.0065827|6|PASS|WARNING|
|v03/orthotropic/coarse/joint/E_1.3|LC04|0.45824|0.45824|0.096074|-0.4577|0.093214|6.8206|35.92|45.516|14.129|0.31247|4.1023e-05|0.0037299|5|PASS|WARNING|
|v03/orthotropic/coarse/joint/screw_0.5|LC04|0.59726|0.59726|0.14419|-0.59656|0.12445|5.7542|42.578|39.642|13.84|0.37044|2.4756e-05|0.0078358|6|PASS|WARNING|
|v03/orthotropic/coarse/joint/screw_2.0|LC04|0.58102|0.58101|0.095598|-0.58032|0.11365|11.838|20.696|59.592|19.321|0.35325|3.8885e-05|0.010661|5|PASS|WARNING|
|v03/orthotropic/coarse/joint/contact_10|LC04|0.60013|0.60012|0.12496|-0.59942|0.11996|8.6774|28.234|51.995|14.859|0.24581|3.302e-05|0.0043423|5|PASS|WARNING|
|v03/orthotropic/coarse/joint/contact_50|LC04|0.57699|0.57698|0.10841|-0.5763|0.11707|9.2901|26.372|47.473|13.584|0.39895|5.5033e-06|0.0067751|5|PASS|WARNING|
|v03/orthotropic/coarse/joint/contact_100|LC04|0.57277|0.57276|0.10658|-0.57208|0.11656|9.6629|25.355|46.539|13.438|0.53442|1.1241e-05|0.011872|6|PASS|WARNING|
|v03/orthotropic/coarse/joint/gap_0.2|LC04|0.96619|0.96587|0.33154|-0.96521|0.11409|27.236|8.9956|100.96|61.086|0.31272|2.1887e-05|0.010601|7|PASS|WARNING|
|v03/orthotropic/coarse/joint/gap_0.5|LC04|1.3513|1.3191|0.67927|-1.3159|0.11698|39.856|6.1471|134.9|112.64|0|7.6038e-06|0.0018842|1|PASS|WARNING|
|v03/orthotropic/coarse/joint/rt_True|LC04|0.64131|0.64131|0.12946|-0.64049|0.11665|9.0336|27.121|50.209|14.168|0.41571|1.4934e-05|0.0039048|6|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC08|0.19417|0.038067|0.19194|-0.014938|0.0077771|3.8928|62.937|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|2.8313e-06|0.0010206|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC09|0.38772|0.075866|0.38295|-0.015188|0.014771|7.5033|32.652|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|1.7938e-05|0.0029794|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC10|1.7579|0.34285|1.736|-0.016778|0.064155|33.574|7.2974|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|6.1405e-05|0.016931|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/fixed/base|LC11|0.58543|0.58356|0.14939|-0.2244|0.037011|19.413|12.62|NOT EVALUATED|NOT EVALUATED|NOT EVALUATED|3.3158e-05|0.009149|NOT EVALUATED|PASS|WARNING|
|v03/orthotropic/fine/joint/base|LC08|4.337|0.95492|4.249|0.10563|0.37931|44.26|5.5355|115.11|63.319|1.2637|1.7913e-05|0.0043772|8|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC09|9.2634|2.0931|9.0635|0.29146|0.81293|94.83|2.5836|246.25|136.47|2.6883|4.5671e-05|0.014436|8|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC10|43.992|10.262|43.071|1.5933|3.8512|454.36|0.53922|1173.2|667.53|12.282|0.00010615|0.032937|8|PASS|FAIL|
|v03/orthotropic/fine/joint/base|LC11|0.83554|0.83164|0.17471|-0.35816|0.14964|11.26|21.758|65.264|18.539|0.67002|2.7089e-05|0.0082258|5|PASS|WARNING|
|v03/isotropic/fine/joint/base|LC02|0.15648|0.15648|0.039288|-0.14137|0.037288|3.0558|80.175|21.694|6.5952|0.14742|5.9169e-06|0.0060053|5|PASS|WARNING|
|v03/isotropic/fine/joint/base|LC03|0.44|0.43775|0.091866|-0.24557|0.084427|7.1899|34.076|41.743|11.623|0.48984|3.0514e-05|0.011263|8|PASS|WARNING|
|v03/isotropic/fine/joint/base|LC04|0.48369|0.48369|0.10318|-0.48297|0.11878|10.015|24.463|53.59|14.072|0.35542|4.5774e-05|0.010089|5|PASS|WARNING|
|v03/isotropic/fine/joint/base|LC05|8.536|1.9755|8.3768|0.068309|0.74366|98.972|2.4755|260.71|139.85|2.6044|2.423e-05|0.0075943|8|PASS|FAIL|
|v03/isotropic/fine/joint/base|LC06|38.616|8.8713|37.756|1.3898|3.4166|445.89|0.54946|1159.9|644.29|11.244|0.00010632|0.028061|8|PASS|FAIL|
|v03/isotropic/fine/joint/base|LC07|1.4496|0.53633|1.3514|0.2075|0.019054|53.645|4.5671|289.27|153.78|1.9386|4.2987e-05|0.02172|7|PASS|WARNING|

## 同条件の板厚比較
差分は v03 − v02。全組合せと収束率は comparison.csv と convergence.csv を参照。

|v02 条件|量|v02|v03|差|変化 %|
|---|---|---:|---:|---:|---:|
|v02/isotropic/fine/fixed/LC01/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC01/base|max_norm|0.012525|0.013134|0.0006094|4.87|
|v02/isotropic/fine/fixed/LC01/base|top_norm|0.012513|0.013126|0.0006128|4.9|
|v02/isotropic/fine/fixed/LC01/base|steel_ip_vm|0.47682|0.41596|-0.06086|-12.8|
|v02/isotropic/fine/fixed/LC01/base|rotation_deg|0.00083798|0.0004797|-0.0003583|-42.8|
|v02/isotropic/fine/fixed/LC02/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC02/base|max_norm|0.066576|0.085939|0.01936|29.1|
|v02/isotropic/fine/fixed/LC02/base|top_norm|0.066512|0.085881|0.01937|29.1|
|v02/isotropic/fine/fixed/LC02/base|steel_ip_vm|1.9497|3.1805|1.231|63.1|
|v02/isotropic/fine/fixed/LC02/base|rotation_deg|0.0031686|0.0037889|0.0006203|19.6|
|v02/isotropic/fine/fixed/LC03/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC03/base|max_norm|0.17702|0.27489|0.09787|55.3|
|v02/isotropic/fine/fixed/LC03/base|top_norm|0.17702|0.27489|0.09787|55.3|
|v02/isotropic/fine/fixed/LC03/base|steel_ip_vm|6.0264|10.17|4.144|68.8|
|v02/isotropic/fine/fixed/LC03/base|rotation_deg|0.0057986|0.010763|0.004964|85.6|
|v02/isotropic/fine/fixed/LC04/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC04/base|max_norm|0.19421|0.28607|0.09186|47.3|
|v02/isotropic/fine/fixed/LC04/base|top_norm|0.19381|0.28551|0.09171|47.3|
|v02/isotropic/fine/fixed/LC04/base|steel_ip_vm|5.3037|9.4048|4.101|77.3|
|v02/isotropic/fine/fixed/LC04/base|rotation_deg|0.0080989|0.012284|0.004185|51.7|
|v02/isotropic/fine/fixed/LC05/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC05/base|max_norm|0.56822|0.31394|-0.2543|-44.8|
|v02/isotropic/fine/fixed/LC05/base|top_norm|0.56242|0.31394|-0.2485|-44.2|
|v02/isotropic/fine/fixed/LC05/base|steel_ip_vm|15.344|19.907|4.563|29.7|
|v02/isotropic/fine/fixed/LC05/base|rotation_deg|0.025332|0.015341|-0.009991|-39.4|
|v02/isotropic/fine/fixed/LC06/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC06/base|max_norm|1.9338|1.1113|-0.8225|-42.5|
|v02/isotropic/fine/fixed/LC06/base|top_norm|1.9337|1.1113|-0.8224|-42.5|
|v02/isotropic/fine/fixed/LC06/base|steel_ip_vm|36.502|22.006|-14.5|-39.7|
|v02/isotropic/fine/fixed/LC06/base|rotation_deg|0.057574|0.023516|-0.03406|-59.2|
|v02/isotropic/fine/fixed/LC07/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/fixed/LC07/base|max_norm|0.045495|0.035913|-0.009582|-21.1|
|v02/isotropic/fine/fixed/LC07/base|top_norm|0.045495|0.035913|-0.009582|-21.1|
|v02/isotropic/fine/fixed/LC07/base|steel_ip_vm|4.277|2.3419|-1.935|-45.2|
|v02/isotropic/fine/fixed/LC07/base|rotation_deg|0.0029586|0.0011288|-0.00183|-61.8|
|v02/orthotropic/fine/fixed/LC01/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC01/base|max_norm|0.014225|0.016058|0.001833|12.9|
|v02/orthotropic/fine/fixed/LC01/base|top_norm|0.014206|0.016044|0.001838|12.9|
|v02/orthotropic/fine/fixed/LC01/base|steel_ip_vm|0.41447|0.52341|0.1089|26.3|
|v02/orthotropic/fine/fixed/LC01/base|rotation_deg|0.0011716|0.0010295|-0.0001421|-12.1|
|v02/orthotropic/fine/fixed/LC02/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC02/base|max_norm|0.07502|0.10478|0.02976|39.7|
|v02/orthotropic/fine/fixed/LC02/base|top_norm|0.074943|0.1047|0.02976|39.7|
|v02/orthotropic/fine/fixed/LC02/base|steel_ip_vm|2.1702|4.2003|2.03|93.5|
|v02/orthotropic/fine/fixed/LC02/base|rotation_deg|0.0043821|0.00843|0.004048|92.4|
|v02/orthotropic/fine/fixed/LC03/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC03/base|max_norm|0.30394|0.49698|0.193|63.5|
|v02/orthotropic/fine/fixed/LC03/base|top_norm|0.30394|0.49698|0.193|63.5|
|v02/orthotropic/fine/fixed/LC03/base|steel_ip_vm|7.9418|15.774|7.832|98.6|
|v02/orthotropic/fine/fixed/LC03/base|rotation_deg|0.015387|0.02961|0.01422|92.4|
|v02/orthotropic/fine/fixed/LC04/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC04/base|max_norm|0.2599|0.42681|0.1669|64.2|
|v02/orthotropic/fine/fixed/LC04/base|top_norm|0.2599|0.42602|0.1661|63.9|
|v02/orthotropic/fine/fixed/LC04/base|steel_ip_vm|6.7361|13.29|6.554|97.3|
|v02/orthotropic/fine/fixed/LC04/base|rotation_deg|0.013257|0.025494|0.01224|92.3|
|v02/orthotropic/fine/fixed/LC05/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC05/base|max_norm|0.91709|0.55821|-0.3589|-39.1|
|v02/orthotropic/fine/fixed/LC05/base|top_norm|0.91709|0.55821|-0.3589|-39.1|
|v02/orthotropic/fine/fixed/LC05/base|steel_ip_vm|20.83|27.512|6.682|32.1|
|v02/orthotropic/fine/fixed/LC05/base|rotation_deg|0.051632|0.043407|-0.008224|-15.9|
|v02/orthotropic/fine/fixed/LC06/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC06/base|max_norm|3.0437|1.7426|-1.301|-42.7|
|v02/orthotropic/fine/fixed/LC06/base|top_norm|3.0437|1.7426|-1.301|-42.7|
|v02/orthotropic/fine/fixed/LC06/base|steel_ip_vm|51.985|32.778|-19.21|-36.9|
|v02/orthotropic/fine/fixed/LC06/base|rotation_deg|0.13275|0.063729|-0.06902|-52|
|v02/orthotropic/fine/fixed/LC07/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/fixed/LC07/base|max_norm|0.094443|0.073261|-0.02118|-22.4|
|v02/orthotropic/fine/fixed/LC07/base|top_norm|0.094443|0.073261|-0.02118|-22.4|
|v02/orthotropic/fine/fixed/LC07/base|steel_ip_vm|5.2405|3.34|-1.901|-36.3|
|v02/orthotropic/fine/fixed/LC07/base|rotation_deg|0.003184|0.0019781|-0.001206|-37.9|
|v02/isotropic/fine/joint/LC02/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/joint/LC02/base|max_norm|0.086977|0.15648|0.0695|79.9|
|v02/isotropic/fine/joint/LC02/base|top_norm|0.086866|0.15639|0.06953|80|
|v02/isotropic/fine/joint/LC02/base|steel_ip_vm|2.1097|3.0558|0.9461|44.8|
|v02/isotropic/fine/joint/LC02/base|pull_N|19.423|21.694|2.271|11.7|
|v02/isotropic/fine/joint/LC02/base|shear_N|7.4537|6.5952|-0.8585|-11.5|
|v02/isotropic/fine/joint/LC02/base|rotation_deg|0.016375|0.037288|0.02091|128|
|v02/isotropic/fine/joint/LC03/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/joint/LC03/base|max_norm|0.23721|0.44|0.2028|85.5|
|v02/isotropic/fine/joint/LC03/base|top_norm|0.23721|0.44|0.2028|85.5|
|v02/isotropic/fine/joint/LC03/base|steel_ip_vm|3.8146|7.1899|3.375|88.5|
|v02/isotropic/fine/joint/LC03/base|pull_N|39.475|41.743|2.268|5.75|
|v02/isotropic/fine/joint/LC03/base|shear_N|14.74|11.623|-3.117|-21.1|
|v02/isotropic/fine/joint/LC03/base|rotation_deg|0.037558|0.084427|0.04687|125|
|v02/isotropic/fine/joint/LC04/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/isotropic/fine/joint/LC04/base|max_norm|0.24471|0.48369|0.239|97.7|
|v02/isotropic/fine/joint/LC04/base|top_norm|0.24439|0.48314|0.2387|97.7|
|v02/isotropic/fine/joint/LC04/base|steel_ip_vm|4.1313|10.015|5.884|142|
|v02/isotropic/fine/joint/LC04/base|pull_N|43.511|53.59|10.08|23.2|
|v02/isotropic/fine/joint/LC04/base|shear_N|15.536|14.072|-1.464|-9.42|
|v02/isotropic/fine/joint/LC04/base|rotation_deg|0.049666|0.11878|0.06912|139|
|v02/orthotropic/fine/joint/LC02/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/joint/LC02/base|max_norm|0.093661|0.16371|0.07005|74.8|
|v02/orthotropic/fine/joint/LC02/base|top_norm|0.093532|0.16359|0.07006|74.9|
|v02/orthotropic/fine/joint/LC02/base|steel_ip_vm|2.3489|2.7594|0.4105|17.5|
|v02/orthotropic/fine/joint/LC02/base|pull_N|19.048|21.02|1.972|10.4|
|v02/orthotropic/fine/joint/LC02/base|shear_N|7.6394|6.8075|-0.832|-10.9|
|v02/orthotropic/fine/joint/LC02/base|rotation_deg|0.016862|0.038321|0.02146|127|
|v02/orthotropic/fine/joint/LC04/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/joint/LC04/base|max_norm|0.30515|0.59845|0.2933|96.1|
|v02/orthotropic/fine/joint/LC04/base|top_norm|0.30515|0.5974|0.2922|95.8|
|v02/orthotropic/fine/joint/LC04/base|steel_ip_vm|4.0346|8.9788|4.944|123|
|v02/orthotropic/fine/joint/LC04/base|pull_N|42.298|51.066|8.768|20.7|
|v02/orthotropic/fine/joint/LC04/base|shear_N|15.883|14.283|-1.6|-10.1|
|v02/orthotropic/fine/joint/LC04/base|rotation_deg|0.049052|0.11811|0.06906|141|
|v02/orthotropic/fine/joint/LC05/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/joint/LC05/base|max_norm|13.938|9.8249|-4.113|-29.5|
|v02/orthotropic/fine/joint/LC05/base|top_norm|13.737|9.6273|-4.11|-29.9|
|v02/orthotropic/fine/joint/LC05/base|steel_ip_vm|117.34|99.275|-18.07|-15.4|
|v02/orthotropic/fine/joint/LC05/base|pull_N|312.48|259.89|-52.59|-16.8|
|v02/orthotropic/fine/joint/LC05/base|shear_N|165.69|142.73|-22.96|-13.9|
|v02/orthotropic/fine/joint/LC05/base|rotation_deg|1.2095|0.84444|-0.3651|-30.2|
|v02/orthotropic/fine/joint/LC06/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/joint/LC06/base|max_norm|58.653|43.753|-14.9|-25.4|
|v02/orthotropic/fine/joint/LC06/base|top_norm|58.653|43.753|-14.9|-25.4|
|v02/orthotropic/fine/joint/LC06/base|steel_ip_vm|511.99|448.85|-63.14|-12.3|
|v02/orthotropic/fine/joint/LC06/base|pull_N|1329.6|1164.3|-165.3|-12.4|
|v02/orthotropic/fine/joint/LC06/base|shear_N|706.37|648.6|-57.77|-8.18|
|v02/orthotropic/fine/joint/LC06/base|rotation_deg|5.1696|3.8485|-1.321|-25.6|
|v02/orthotropic/fine/joint/LC07/base|mass_kg|20.812|21.457|0.6453|3.1|
|v02/orthotropic/fine/joint/LC07/base|max_norm|1.8419|1.7252|-0.1167|-6.34|
|v02/orthotropic/fine/joint/LC07/base|top_norm|1.8419|1.7252|-0.1167|-6.34|
|v02/orthotropic/fine/joint/LC07/base|steel_ip_vm|63.237|55.345|-7.892|-12.5|
|v02/orthotropic/fine/joint/LC07/base|pull_N|306.19|293.04|-13.15|-4.29|
|v02/orthotropic/fine/joint/LC07/base|shear_N|159.38|154.93|-4.451|-2.79|
|v02/orthotropic/fine/joint/LC07/base|rotation_deg|0.031735|0.023888|-0.007847|-24.7|