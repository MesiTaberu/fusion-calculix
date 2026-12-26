# StandFEM | Fusion と CalculiX で家具を解析する

**共通解析（管理者向け・非公開）**　[デスク v02 / v03](https://github.com/MesiTaberu/furniture-fem/actions/workflows/desk.yml) ・ [D430 / D425〜D427](https://github.com/MesiTaberu/furniture-fem/actions/workflows/joints.yml) ・ [起動方法](docs/github_actions.md#共通解析)

Colab を使う場合は上のリンクから main を選択。PC では `python run_fem.py desk backend=colab loadcases=LC04`。共通側にアクセスできるアカウントが必要です。

共通側の既定設定では、保有 CU があると `colab` は GitHub CPU で計算し、`colab-only` は起動を見送ります。今回だけ保有 CU を使う場合は `backend=colab-prepaid` を選びます。実行先は結果の `backend.json` で確認できます。

[STEPと条件ファイルだけで自動解析](docs/two_file_study.md) ・ [D426の入力](studies/d426) ・ [手動実行](https://github.com/MesiTaberu/fusion-calculix/actions/workflows/standfem.yml)

[D427 金具の6案と締結力低下後の比較](docs/results/d427/README.md)

## v03　全木板30 mm、脚なし、底面固定

[編集用Fusion](variants/v03/cad/OakStand_v03_30mm.f3d) ・ [STEP](variants/v03/cad/stand.step) ・ [形状](docs/v03_design.md) ・ [解析比較](docs/v02_v03_comparison.md) ・ [78ケース](docs/results/summary.csv) ・ [検証](docs/validation.md)

**現仕様での製作判断は保留。** 接合詳細モデルで左右50 N時に4.34 mm。ねじ耐力と接触剛性は未確認。

Python 3.12、CalculiX、Gmsh用の共有ライブラリが必要。プロジェクト直下から実行する。

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.matrix --variant v03 --mesh coarse --material orthotropic --connection both --loadcases LC04
python -m scripts.baseline
```

単発は out/report.html、比較一式は results/baseline/report.html。次の単発実行で旧結果は .femcache に移動する。[材料](docs/material_properties.md) ・ [出典](docs/material_references.md) ・ [iPhoneで実行](docs/github_actions.md) ・ [CI](docs/cicd.md) ・ [Colab](docs/colab_cli_setup.md) ・ [Fusion連携](docs/fusion.md)

## 比較基準 v02　脚なし・底板下面を全面固定

[解析条件と再現手順](variants/flat/README.md) ・ [編集用Fusionモデル](variants/flat/cad/OakStand_v02_NoFeet.f3d) ・ [STEP](variants/flat/cad/stand.step) ・ [7荷重ケースの結果](variants/flat/summary.csv)

本体高さは700 mm。突出量5〜10 mmの丸パッドは未モデル化。底面固定での結果はパッド設置時の転倒や滑りの判断には使えない。以下の基準モデルとレポートは脚付きの旧版に対応する。

## 基準版 v01　脚付き

最初に [解析レポート](docs/report.md) と [検証環境・出典](docs/references.md) を参照。対象は天板幅700 mmの OakStand_10deg_R40_v01。元のFusionファイルを変更せず、エクスポートしたSTEPと寸法表を入力する。現状の脚で角荷重と水平荷重は静的に成立しない。設計認証・許容荷重の決定には使えない。

## このPCで開く

PowerShellで本フォルダに移動し、次を実行する。解析済みフォルダがある場合は再計算不要。

```powershell
.\.venv\Scripts\python -m src.view --case LC04
.\.venv\Scripts\python -m src.view --folder results/fine/joint/LC04 --case LC04 --field UZ --scale 150
```

初回配布先のWindowsではPython 3.12とPowerShellで `./scripts/windows.ps1` を実行。ローカルの.venvとtools内に設置し、Conda Forgeのwin-64パッケージをAPIのSHA256と照合して展開する。標準のconda環境でccxがPATH上にある場合はvenvにrequirements.txtを導入してもよい。WSL2 UbuntuではLinux側の作業コピーで `bash scripts/setup.sh`。以後は `source .venv/bin/activate` 。既存Windowsの.venvと共有しない。

## Fusionの操作

1. Windowsで `./scripts/install.ps1` を実行。今回のPCには配置済み。Fusionのユーティリティから「スクリプトとアドイン」を開き、アドインの StandFEM を実行する。認識されない場合は同画面から %APPDATA%/Autodesk/Autodesk Fusion 360/API/AddIns/StandFEM を追加する。自動起動はオフ。
2. 対象の修正版を開き、ソリッド環境の StandFEM → Post → Contour。LC04・Umag・倍率150が初期値。部品、表示密度、ケース、成分、変形倍率を変更可能。倍率0は原形、1は実寸。薄い変形を確認するときはCADボディを非表示にする。Legendは全外表面の色範囲を数値表示し、Probeは表面節点ID指定。Animationは倍率を7段階で更新。Clear Resultsで専用グループを削除する。
3. Solver → Import Results で任意の *.surface.json を選択。例は results/fine/joint/LC04/LC04.surface.json。外形寸法と原点が一致しない場合は中止する。同じ外形で内部が違うモデルは目視でも確認する。Fullは二次三角形を4分割、Lightは角頂点のみ。倍率を掛けた座標をcmに変換し、色は外表面全体の最小最大で正規化する。
4. Pre の5項目は対応YAMLをメモ帳で開く。Connectionは接合解析・感度試験用。Export STEPはcad/export_番号へSTEPとparts.jsonを新規保存し、現在の基準CADを上書きしない。別モデルに切り替えるときはconfig/geometry.yamlのパスと部品名、荷重、床を更新する。
5. Solver → Generate Analysis で細メッシュ生成、Pre → Export INP で入力更新。Run Local はメッシュから完全結合の全荷重を再計算し、外部Pythonで処理する。Solver Logは results/run.log。Export Colab Packageは colab.zip をローカルに作る。外部プロセス終了を確認してから次の操作をする。締結、板厚比較、直交異方性解析は下のPythonコマンドで行う。

## 再計算

仮想環境のpythonを使用しプロジェクト直下で実行。各レベルの計算は同名の派生ファイルを更新する。新規モデルは作業コピーを分ける。

```sh
python -m src.beam
python -m src.pipeline all coarse
python -m src.pipeline all fine
python -m src.connect fine LC04
python -m src.study
python -m scripts.panels
python -m pytest -q
```

- 一括追試は `python -m scripts.full`、次いで `python -m scripts.plot`。3水準、床固定比較、木材異方性、接触ばね、感度を処理する。梁と板厚感度は別コマンド。図表は基準解析時の保存版。
- 分割実行は `python -m src.mesh coarse` → `python -m src.deck coarse` → `python -m src.solve results/coarse/minimal` → `python -m src.post coarse`。Gmshの二次四面体の最後の2節点を交換し、全辺中点、体積、品質を照合。粗・中・細の目標寸法は49・34・24 mm。金具は局所寸法係数0.52。
- `python -m src.pipeline cases coarse` で生成済みメッシュの独立ジョブを実行。cases/LCxxの各ファイルが原本。直下の連結FRD/DATは内部読込み専用。通常の単一FRDが必要ならallを使う。計算済み入力とccxのSHA256、出力存在を確認し、未完了だけ再実行。ログは各solver.log、CPU・RAM・時間はdone.json。独立ケースは並列多重起動せず、使用可能CPU・RAMに応じ1〜4スレッド。接触反復のdone.jsonは最終反復のみ。
- `python -m src.view --case LC03 --part Oak --cut --edges --field VM --probe 0 -225 850 --save` で断面・メッシュ・座標照会・画像保存。成分はUmag、UX/Y/Z、VM、principal1〜3、SXXなど6応力とEXXなど6ひずみ。--saveを外すと対話画面。VTUとsurface.jsonはその都度生成する。
- 完全結合のNPZはu＝DAT節点、S・E＝FRD外挿平均（xx yy zz xy yz zx）、ip＝DAT積分点（xx yy zz xy xz yz）、energy＝要素ひずみエネルギー。VMの部品境界平均は参考表示。鋼材比較には積分点を使う。接合版はsolution.npzとsplit.npzを使用。CSVのI・Jとpart0、rowは0始まり、Fusionの節点IDとccxは1始まり。
- 詳細な接合部は本CAD専用。config/study.yaml の cad_screws は片脚1列の位置と分散点数、screwは仮定ばね。形状変数とねじ数の一因子解析は独立の2D骨組。3D版の金具寸法を変えるにはCADと埋込み面指定を更新し再メッシュする。汎用部はSTEP照合、メッシュ、INP、実行、データ変換。荷重面は水平な最上面、床は平面を想定し、支持点・木目・断面・部品別指標は対象ごとに見直す。

## Colab

[17ステップのノート](notebooks/colab_analysis.ipynb) にSTEP・設定・解析Pythonを同梱した。非公開の作業用として扱う。Google Colabの「ノートブックをアップロード」で開き、無料CPUで順番に実行。既定は粗メッシュ、Driveを使わず最後に結果をダウンロード。Driveへの保存と復旧にはセル03でuse_drive=Trueを指定し、権限を確認。中断後は環境構築から再実行し、同じ設定・レベルを使う。セッション終了後にDrive未保存の結果は残らない。コード・CAD変更後は `python -m scripts.notebook` で再生成するか、信頼できる新しいcolab.zipを /content に配置する。セル04は作業コピーを再展開する。Drive容量超過時はノート自体の作成も失敗し得る。

## ファイル

- config/ は入力、cad/ は基準形状、src/ は解析ライブラリ、models/ は梁検証、fusion_addin/ は標準ライブラリとadsk専用、.agents/skills/ は10手順。
- results/ はローカルの大容量計算結果。配布ZIPにはソース、検証用入力と代表結果を収録。全FRD・DATを含む完全な出力は上記手順で再生成可能。
- [検証レポート](docs/report.md) と [参照元](docs/references.md) は解析開始時の記録。入力変更後に値を再利用しない。

## 配布物の作成

配布用のレポートには Python の markdown パッケージが必要。python -m scripts.release でHTMLとStandFEM.zipを作成する。パッケージには基準STEPと比較表、代表的な入力と出力が含まれる。ccxやライブラリのバイナリは含まない。
