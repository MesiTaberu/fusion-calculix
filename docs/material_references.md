# 購入仕様と定数の根拠

## KANADEMONO の商品確認

|対象|公式表示から確認した事項|解析時の扱い|
|---|---|---|
|[TT-K31 無垢 ホワイトオーク](https://kanademono.design/products/tt-k31)|厚30 mm、ホワイトオーク材。マットウレタンニス塗装またはオイル仕上げ|700×450 mm、長手を木目方向とする幅はぎの無垢板を想定|
|[TT-K03-UN ラバーウッド](https://kanademono.design/products/tt-k03-un)|厚30 mm、無塗装。集成材のブロック幅には約30〜50 mmのばらつき。使用前に塗装を前提とした商品|集成ブロックの主繊維方向を板の長手に揃えた等価材|
|[TT-K46 ホワイトオーク](https://kanademono.design/products/tt-k46)|表裏に化粧繊維板、芯は24 mmランバーコア|本解析の対象外。変更時は芯と表層ごとの再モデル化が必要|

メーカーの[木材用語解説](https://kanademono.design/blogs/topics/knowledge-1)では幅方向のみを接合する幅はぎと、ブロックを繋いだ集成材を区別している。個々の出荷材の構成、木取り、学名、接着剤、乾燥工程、含水率、方向別の弾性係数や保証耐力は、参照した商品仕様だけでは確定できない。幅はぎは購入計画に基づく仮定。注文前に700×450 mmの選択可否、長手継ぎ、木目方向、加工後の仕上げを確認する。完成品の耐荷重表記から板の弾性率は算出していない。

## ホワイトオーク

1. [The Wood Database / White Oak](https://www.wood-database.com/white-oak/) の Quercus alba に対する乾燥時の代表密度755 kg/m³と弾性率12.15 GPaを使用。ホワイトオークという流通名のみで学名を保証できない。
2. [USDA Forest Products Laboratory, Wood Handbook, FPL–GTR–282 (2021), chapter 5](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr282/fpl_gtr282.pdf#page=118) の表5–1から、含水率約12%のwhite oakのER/EL=0.163、ET/EL=0.072、GLR/EL=0.086を採用。表5–2のνLR=0.369、νLT=0.428、νRT=0.618を採用。実測表の逆方向比は独立に使わず相反関係から決める。
3. 同表ではwhite oakのGLTとGRTが空欄。GLTには近縁のred oakのGLT/EL=0.081を採用。GRTは同じ表の広葉樹sweetgum、black walnut、yellow-poplarのGRT/ELの平均約0.01767を0.018に丸めた。初期候補の729、182.25 MPaから984.15、218.7 MPaへ変更した。いずれもホワイトオークの実測ではなく、部材ごとに試験値が得られれば差し替える。
4. 曲げMOEはせん断変形を含むため、直接引張で測るELと一致しない。同章の概算補正は約+10%（12150なら13365 MPa）。試験スパンや測定方法が商品で未確認であり、M01〜M04では基準ELを揃え、材料方向差と板厚差を調べた。+10%補正を二重適用しない。

## ラバーウッド

- [The Wood Database / Rubberwood](https://www.wood-database.com/rubberwood/) の Hevea brasiliensis の乾燥時密度595 kg/m³、MOE 9.07 GPaを採用。[Malaysian Timber Council / Rubberwood](https://mtc.com.my/resources-TechnicalInfo) では気乾時9240 MPa、生材8800 MPa。採用値は前者より約1.8%低い。製品集成材の直接引張試験値は未取得。
- [Nadir, Nagarajan & Midhun (2014), European Journal of Wood and Wood Products 72, 749–758](https://doi.org/10.1007/s00107-014-0842-4) は同樹種の圧縮およびIosipescuせん断試験を報告している。樹種別に直接データを探す際の一次研究で、ここでは論文の全数表を確認できていない。
- 採用した横方向定数は [Olaniran, ETH Zürich, Diss. 25884, p.28, Table 2](https://doi.org/10.3929/ethz-b-000373614) の同樹種に関する二次資料。ER=2324、ET=793 MPa、せん断面の記載順LT/LR/RTをGLR=1070、GLT=1008、GRT=256 MPaに並べ替えた。表では引張とせん断の区別や試験条件に制約があり、原著の試験法・含水率・せん断行の意味は要照合。これらの値は感度比較用の暫定値で、既存のオーク比転用から独立している。
- νの向きと測定条件を明確に確認できる同樹種の数表は未取得。USDA表5–2の広葉樹sweetgumから0.325、0.403、0.682を一組で移植した。散孔性広葉樹の一例で、似た弾性定数を保証するものではない。特にR/Tの横方向に大きな不確かさが残る。査読論文の原数表の確認または側板用端材の圧縮時横ひずみ計測を優先する。

## SS400

[中部鋼鈑のJIS G3101表](https://www.chubukohan.co.jp/product/jis/product01/) と [日本製鉄の鋼種資料](https://www.nipponsteel.com/product/construction/handbook/pdf/5-33.pdf) を照合し、t3 mmの初期比較値として降伏点245 MPaを使用。E、ν、密度は依頼仕様の設計仮定。参考は[JFE スチール構造材資料](https://www.jfe-steel.co.jp/products/building/assets/pdf/binran/binran_chapter04.pdf#page=2)。実際の薄板の材質証明、曲げ加工後の性状、ねじ穴・曲げRの局部応力は別途確認する。
