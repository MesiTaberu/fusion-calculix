# 動作記録と参照元

## 確認範囲

- Windows実機、Python 3.12.10、Fusion 2707.1.23、Gmsh 4.15.2、CalculiX 2.24、PyVista 0.49.3。依存バージョンはwindows.lockとscripts/windows-packages.json。細メッシュ7ステップの初回解法は約22秒、RSS最大約474 MB、4スレッド。前処理と後処理は別。3水準と接触結果はquality.csv、convergence.csv、joints.csv。外表面22,564頂点と45,128三角形、座標APIの最大差0.0000038 cm、RGBA全値一致。天板のみの軽量表示2,952三角形。メニュー3群21コマンドの登録・解除と描画関数を実機試験。全操作の通し試験は未実施。
- WSLコマンドは未インストールと応答したため、Ubuntuスクリプトは未実行。Windowsのシステム機能には変更なし。
- 実ColabのCPUは2、RAM約12.67 GB。Python 3.13.18、aptのcalculix-ccx 2.21、libglu1-mesa、libegl1、libgl1、pipのGmsh 4.15.2、PyVista 0.49.3、meshio 5.3.5を確認。単位長C3D4でE=600、ν=0、X方向1 N、自由度1個、計算Ux=0.010000 mm。Google Drive容量超過およびChrome拡張のローカルファイル転送権限がなく、クラウド上での家具計算と永続保存は未試験。CADは送信していない。
- 数値検証は梁2種、全7ケース、床固定比較、異方性感度、木板と金具の圧縮接触、木ネジの分散ばね、38行の骨組比較、10行の板厚比較。滑り・浮上後の床接触、ねじ山・穴縁、材料破壊、疲労、固有振動、DOE、規格認証は対象外。

## 技術資料

- [CalculiX 配布元](https://www.calculix.de/) と [Dhondtの公式ページ](https://www.dhondt.de/)、[ccx 2.24マニュアル](https://www.dhondt.de/ccx_2.24.pdf) 6.2.7、6.2.41、6.2.42、7.121。SPRING2とORIENTATIONで固定局所方向を指定する。SPRINGAの変形依存方向は採用していない。
- [Gmsh リファレンス](https://gmsh.info/doc/texinfo/gmsh.html) のOCC fragment、element ordering、getElementQualities。[ccx2paraview](https://github.com/calculix/ccx2paraview) はASCII FRD変換候補。今回の出力とDATの相互照合用に限定パーサーを実装。バイナリ、別の出力順、複数増分を一般的に解釈する機能はない。
- [PyVista](https://docs.pyvista.org/) のUnstructuredGrid、warp_by_vector、clipを使用。[ColabのFAQ](https://research.google.com/colaboratory/faq.html) を参照し対話実行を前提にした。
- Autodesk公式の [サンプル](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomGraphicsSample_Sample.htm)、[座標](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CustomGraphicsCoordinates_create.htm)、[三角形](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CustomGraphicsGroup_addMesh.htm)、[頂点色](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CustomGraphicsVertexColorEffect_create.htm)。実機ではCustomGraphicsCoordinates.colorsにRGBAを設定してmesh.colorに効果を付与した。
- 木材の暫定密度・弾性率は [ホワイトオーク](https://www.wood-database.com/white-oak/) と [ラバーウッド](https://www.wood-database.com/rubberwood/) の代表値に照合。異方性比は [USDA Wood Handbook 第5章](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr282/chapter_05_fpl_gtr282.pdf) 表5–1。欠落定数は仮定として明示した。材等級の保証値ではない。
- [木ネジ引抜・支圧剛性の研究](https://www.sciencedirect.com/science/article/pii/S0950061822020542)、[ねじの軸力分布実験](https://link.springer.com/article/10.1007/s00107-021-01740-0)、[製品別技術評価の例](https://www.dibt.de/pdf_storage/2022/ETA-12%210063%288.06.03-114%2122%29e.pdf)。径、埋込み長、繊維方向の依存性があり、本件と同条件の製品データは未決定。解析ばねの数値をこれらの資料から直接転用していない。
- [JIS S 1205](https://webdesk.jsa.or.jp/books/W11M0090/index/?bunsyo_id=JIS+S+1205%3A1998)、[机・テーブル試験方法の解説](https://www.boken.or.jp/find_items/lifestyle_goods/furniture_interior/desk/48462/)、[EN 527-2のBSI案内](https://knowledge.bsigroup.com/products/office-furniture-work-tables-safety-strength-and-durability-requirements)。規格本文全条項との適合照合は行っていない。

## 配布前の追試

- Notebookのセル02〜17はWindows上で同梱のZIPを展開し、作業先をローカルに置換して実行した。依存インストール、Drive、ブラウザダウンロードはこの試験から除外し、結果ZIPの作成まで確認。初回はdocs未作成で停止したため梁検証側を修正した。
- 3Dばね版のLC04もFusionで頂点26,996・三角形53,944を確認した。分離した部品の境界面を含む。色配列は一致し、最大座標差は0.0000038 cm。表示凡例は全表面の最小−0.288566 mm、最大+0.047603 mm。上面のみの集計と対象範囲が異なる。
