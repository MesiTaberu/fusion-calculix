# 再計算

mainのルートで実行。engineにea887129ce456007af5edaf59225b005dccf0d0eをチェックアウトし、同版requirementsを導入。NumPy 2系を使用。図の日本語フォントはJP_FONTで指定できる。

1. python -m automation.d427.search427 と python -m automation.d427.long427 で2回の候補表を生成。
2. python -m automation.d427.cad427 2406 でE案を生成。結合した表の1始まりの番号はAから順に1、3、2、41、2406、4219。既存STEPはstudiesの各フォルダに保存。
3. 各フォルダをStandFEM model + conditionsで実行し、D425、D426、A〜FのArtifactを展開。python -m automation.d427.score427 の引数に展開した8ディレクトリを渡す。解析結果の要約はall.csvに保存済み。
4. python -m automation.d427.plot427 で比較図を作成。selected.csvのRは最大幅の半分、belly・waist・tipはベジェ制御点の幅方向座標。
