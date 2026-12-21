# D428 設計と再現手順

基準は [D427E](../../../studies/d427e) の家具全体。比較元の [D427 ローカル最適化](https://github.com/MesiTaberu/fusion-calculix/tree/e8cf804/experiments/d427_local) は上部金具単体の比較。P1 は D427D から単体質量 289.82 → 272.20 g、3.3 mm メッシュで変位 +1.09%。治具での結果を家具全体の順位に混ぜていない。D428 の各試行は別フォルダで保存。

## 何を変えたか

- 上下独立に片翼2〜6本、M5/M6、SS400の板厚4.5/5/6、曲げ内R5/6/6.5、長さ76〜112、根元幅48〜66 mm。根元から8 mmまで等幅、以降は左右の5次 Bézier 輪郭。長さ・幅と3制御量を可変にした。自由曲線の範囲はこの族に限定。
- 穴中心は仮想内角から各翼に沿うX、金具中央から奥向きY。対称対、非対称、千鳥、三角・台形状の配列を生成して0.5 mm刻みに丸めた。各層で前側中心の前端距離62〜105、後側中心の後端距離65〜115 mm。左右と同じ金具の両翼は共通化。全8個の個別配置や両翼別パターンは未探索。
- 700×450×700 mm、板厚30、10°、底面Z150、天板上面Z850、上下80/100°のまま。12ソリッド。金具の実体を木部から差し引いた面一の理想掘り込み。外部に突き出す補強を追加していない。開口側からの全視点での不可視性、木工工具の内隅R、塗膜、実加工の嵌合は未確認。DXFは**各翼の投影寸法用**。曲げ代、スプリングバック、板取りを含む製造展開図ではない。
- [ベッセルのJIS B 1111寸法表](https://www.vessel.co.jp/btob/knowledge/3850.html) に合わせて十字穴付き皿の頭径10/12 mm、通し穴5.5/6.6、90°皿をモデル化。頭径が異なるISO品は再確認が必要。[ムラコシEタイプ寸法表](https://www.yura-sansyo.co.jp/handbook/handbookV8-3-39.pdf) の長さ13、下穴目安7.7〜8/8.7〜9に対し7.8/8.8、深さ14。板厚30から金具と下穴を差し引いて背面10〜11.5を残す。全長16の皿ねじの公称進入は10〜11.5。入口面取や不完全ねじ部を考慮した有効掛かりは要確認。
- [板金の曲げと穴の配置](https://jp.meviy.misumi-ec.com/info/ja/howto/38528/) と [木ねじ周囲ひずみの実験](https://bioresources.cnr.ncsu.edu/resources/timber-screw-connection-study-of-the-strain-along-the-interface-using-optical-measurement-techniques-and-simulations/) を参考にした。後者は鬼目ナットの許容値を与えない。以下の数値は独自の幾何フィルタ。規格適合、工具進入や割裂の保証はない。
- 穴中心間18/20以上、最寄り曲線まで10/11以上、曲げ接線と皿外周に板厚以上、X≥19、奥行端から35以上、Ri≥板厚、皿最大径を円筒控除した穴帯の正味幅10以上。計算は長さ方向121点近似。径16の工具軸を仮定した対向板への概算余裕も [形状検査](geometry.csv) に記録。大型チャックの進入、下穴径と樹種ごとの割裂・引抜き及び隣接ナット相互干渉は試作で要検証。規格による合格判定は行わない。

## 探索

[28次元のLHSとSobol](../../../automation/d428/doe.py) を各8192点。上・下各翼は接触床20 N/mm³、剛な平面の3自由度、引張ばねと鋼板曲げの簡易式で評価。荷重位置の補正、コスト、応力・変位・締結の代替指標を使用。[設計辞書](specs.json.gz) の添字が [ライブラリ](library.csv) の id、[一次パレート](pareto.csv) の u と l に対応する。

[pymooの混合変数](https://pymoo.org/customization/mixed.html) で各層の本数を整数、径を選択、各群を質量順に並べた位置を実数で指定。座標そのものは事前生成カタログ内で選ぶ。[NSGA-II/IIIと逐次学習](../../../automation/d428/opt.py) で評価する5群は締結・木部27%、疲労18%、剛性・低下22%、加工余裕8%、物量25%。[履歴](methods.csv) はNSGAの各世代とExtraTreesの蓄積集合で集計範囲が異なる。3600評価までの最良値はNSGA-II 0.7090、III 0.7284、ET-EI 0.7202。[別のGP-EI](gp.csv) はMatérn、初期72、24点ずつ追加して528評価で0.7309。予算と乱数が違うのでアルゴリズムの優劣は断定しない。計34,662組の一次比較で822組が非支配。GP-EIは独立比較。有限集合・単一シードの探索で大域最適性は未証明。

[感度](sensitivity.csv) は相手側を基準に固定した簡易総合指標へのExtraTrees置換重要度。検証データ23%、6回置換、正の決定係数低下を正規化。未設置の穴をゼロ埋めしたため、x3等に本数の情報も入る。相関を除いた物理的分散寄与率ではない。実FEM出力の代理学習は行っていない。

## 全体FEMと選定規則

底板下面XYZ固定。自重＋常設100 Nに前縁中央1000 NまたはLC11（全面400 N＋前縁500 N）。局所負荷直径100 mm。水平荷重なし。C3D10、直交異方性、線形弾性の木と鋼、小変形。圧縮接触の有効集合、引張限定の等価締結、ラバーウッド側の既存ねじ特性補間、座面のせん断上限を反復。M5とM6で同じばね曲線を使ったため径比較は低信頼。初期入力100 N/本。自重・常設荷重下の**平均軸力**を基準に低下時の平均を30%に合わせ、載荷中は締め代を固定。各ねじが個別に30%となる条件ではない。

[総合順位](ranking.csv) は各載荷値を同条件のD427Eで割り、2荷重均等、初期30%と低下後70%で平均。小さいほど良い。次の100点を0.96倍し、10年想定の中央変位比4点を加えた。実測がないため設計上の選好である。

|評価|点|
|---|---:|
|最大軸力、最大せん断力、全ねじ軸力の変動係数|10、10、5|
|木部応力比、面圧|10、5|
|鋼最大ミーゼス、Goodman振幅、ボルト応力範囲近似|5、7、8|
|全体最大合成変位、接合部回転角|12、8|
|金具質量、締結本数、コスト|6、5、5|
|低下による性能変化、加工誤差感度|2、2|

剛性部門は変位比60%と回転比40%。耐久部門は木部応力比、鋼Goodman振幅、ボルト応力範囲、面圧を同率。コストは金具kg/3を35%、各層の本数×径の和/36を50%、段取りを15%（上下で板厚、径、内Rが違うごとに段取り+25%）。見積額ではない。同本数は総合順位で決定。性能低下は最大変位・せん断・回転の正の増加率の平均に1を加える。誤差感度は各翼256標本でXY±0.5、板厚±0.1、輪郭パラメータ±0.25 mmを独立一様に振り、簡易の軸力・せん断・接触圧・回転・鋼応力の最大比の95百分位に幾何フィルタ逸脱率を加えた。逸脱はRi≥板厚などの仮定に強く依存する。工程の不良率とは異なる。[重みの感度](preferences.csv) は項目ごとに±25%の一様倍率を与え再正規化した2万通り。製品の信頼度ではない。

[全体FEMの3指標非支配集合](pareto-fem.csv) は剛性・耐久・質量。ranking の pareto 列はこれに軸力、せん断、コスト、本数、加工誤差を加えた8指標。差が小さいときも厳密比較する。

## 信頼性

- [全平衡点](runs.csv) の umax は家具全体の最大合成変位、uz は天板最大鉛直変位、center は中央の符号付き鉛直変位。回転は金具重心近傍60 mmの木部相対回転の最大。図の変位は要素隅4節点の大きさの平均。鋼板と寿命はピーク鋼応力の金具で各要素4積分点の最大ミーゼスと最小推定寿命。表示上限で色を飽和させる。
- A/B/C の全体・鋼・穴近傍の指定寸法は36/8/3.8、29/6.5/3、22/5/2.2 mm。[収束](convergence.csv) は隣接2区間とも変位1%、回転1%、軸・せん断3%、鋼ピークと接触圧5%、中央変位0.5%以内を暫定目標とする。局所細分率が一様でなくピーク位置が移る。GCIは採用せず3水準の幅をCで割る。これは誤差上限ではない。追加D/Eは20/4.5/2及び18/4/1.8 mm。stable はA〜C、last_two_stable は最終2区間を示す。B〜Eの対象は30%時の前縁1000 N。
- 独立の摩擦接触検算は CalculiX 面対面ペナルティ20 N/mm³、μ0.3、締結→自重と常設→前縁載荷・除荷3回。締結部の接線剛性を固定し、公称100/30 Nの力対を与えた。平均残存率を再調整する主解析とは異なる。離間・摩擦を含めた影響の目安であり、実ねじの接触検証や耐久試験に相当しない。
- 全体の鋼は205 GPa。P1比較用の単体は210 GPa。上部左前単体は側面Z790未満を固定、上翼の各皿に合計300 Nを均等負荷。BESOは4 mmで座面と曲げを保護し、ひずみエネルギー密度を近傍で平均、除去域を剛性0.001にし再導入可。8回、対象域の15%まで。直接製作する形状ではない。別途 [輪郭の有限差分](margin-trim.csv) で5案を比較し、短縮と中間制御点変更を組み合わせて再CAD化した。
- 木材は [方向別強度](https://github.com/MesiTaberu/fusion-calculix/blob/ea887129ce456007af5edaf59225b005dccf0d0e/config/durwood.yaml) がある成分のみの最大応力比。ラバーウッドのクローン、含水率、オーク繊維引張、RTせん断、接着層、木材損傷、鬼目ナット引抜き・割裂は未検証。ピークは穴や拘束に敏感。
- 鋼板は同じ積分点のテンソル差のミーゼスの半分を振幅とし、平均テンソルの正の最大主応力と400 MPaでGoodman補正。[TienらのSS400曲げ試験](https://jmacheng.not.pl/pdf-214078-133125?filename=Investigation-of-the-Fati.pdf#page=6) は研磨丸棒、両振り181.3〜249.9 MPa。成形板への係数0.55は仮定。図の寿命は範囲外外挿で実寿命の数値判定には使用不可。ボルトは有効径 d=D−0.9382p、軸力差/断面積＋32×6×せん断力ベクトル差の大きさ/(πd³) の仮想6 mm腕、[EN 1993-1-9](https://www.phd.eng.br/wp-content/uploads/2015/12/en.1993.1.9.2005-1.pdf#page=22) を参考とした50 MPa・200万回・傾き3の比較用近似。ねじ山の実応力は未評価。
- [10年仮定](spectrum.csv) は初期締結で日あたり中央300 N×10、前縁500 N×2、偏心300 N・全面300 N・LC11各1、中央1000 N×0.1を3650日。同一位置で損傷を加算してから最大を抽出。Dsteel、Dbolt列は各ケース独立1万回。[木材クリープ](https://research.fs.usda.gov/download/treesearch/37427.pdf) と [締結緩和](https://doi.org/10.1007/s10086-008-0985-1) を参考にした既存室内仮定は木部弾性率0.5倍、締め代30%、自重＋常設100 Nのみで再平衡。10年後の中央変位はシナリオ値。実測が必要なのは実材への挿入・引抜き、残存軸力、繰返し滑り、金具曲げ部のひずみと木部の局所圧縮。耐用年数と着座安全性の判定は保留。

## 再現手順

ブランチ codex/d428-variable から実行。解析エンジンはD426の固定コミットに [差分](../../../automation/d428/engine.patch) を適用。通常の解析は GitHub の trials/任意の英数字名 に model.step と conditions.yaml の2点を置いて push すると変更した案だけ並列実行される。計算条件には [実例](../../../trials/margin/conditions.yaml) の design を含める。元の12部品・原点・角度を維持し、STEP皿穴の円と位置が一致しない入力は停止する。別の家具形状を自動認識する機能はない。手動実行はワークフローが既定ブランチに入った後に利用可能。既定ブランチは未変更。

```bash
git clone -b codex/d428-variable https://github.com/MesiTaberu/fusion-calculix.git d428
cd d428
git clone https://github.com/MesiTaberu/fusion-calculix.git .femcache/engine
git -C .femcache/engine checkout ea887129ce456007af5edaf59225b005dccf0d0e
git -C .femcache/engine apply ../../automation/d428/engine.patch
sudo apt-get install calculix-ccx libglu1-mesa libgl1 libegl1
python -m pip install -r .femcache/engine/requirements.txt ezdxf pymoo scikit-learn
export OPENBLAS_NUM_THREADS=1
python -m automation.d428.doe
python -m automation.d428.opt
python -m automation.d428.bayes
python -m automation.d428.local reference margin trim
python -m automation.d428.trim margin
(cd .femcache/engine && python ../../automation/d428/run.py ../../trials/margin ../../out/margin)
```

- 既存 STEP は自動更新しない。新規設計を書き出すときは cad.export を未使用のフォルダに実行する。一次探索の辞書は specs.json.gz、上位形状は trials。再生成時は既存CADを退避した別作業ツリーを使う。
- 同一環境での再開は同じコマンドを実行する。メッシュと収束済みケースのハッシュで再利用する。Actionsではキー別に保存し、失敗時も完了済みケースがあれば保存を試みる。途中の非線形反復からの再開には未対応。ソルバーはCPU。Colabは既存の scripts.dispatch と同じADC・CPUガードで、out が存在しない専用Linux作業ツリーを用い、python -m automation.d428.colab margin を実行する。--offline で転送用ZIPだけ生成できる。認証情報は含めない。今回は同梱コードをローカルで展開実行し、creep-margin の中央変位差0.007%以内を確認。Colab実機での新ジョブは未検証。
- verification/任意名.txt に B-margin C-margin native-margin relaxed-margin spectrum-margin creep-margin のように空白区切りで記載してpushする。verification/collect.ids に実行IDをまとめてpushすると compact Artifact が生成される。GitHub CLIで gh run download 集計Run番号 -n compact -D .femcache/full を実行し、以下を順番に起動する。通常の詳細Artifactは3日、集計は5日保持。失効後は計算を再実行する。Gitには図、表、設計、検証履歴を保存。
```bash
python -m automation.d428.aggregate
python -m automation.d428.check
python -m automation.d428.plots
python -m automation.d428.verify
python -m automation.d428.report
```
