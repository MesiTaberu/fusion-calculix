# STEPと解析条件から自動実行

[実行画面](https://github.com/MesiTaberu/fusion-calculix/actions/workflows/standfem.yml) ・ [D426入力フォルダ](../studies/d426) ・ [初回実行](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50601287148)

1. 新規案件は studies/d426 を複製して、英数字・ハイフン・アンダースコアで案件名を付ける。先頭は英数字。
2. model.step と conditions.yaml を同じフォルダに置いて main にまとめてコミット。既存案件では片方だけ更新できる。変更された案件のみ自動解析。複数案件は最大2並列で、同じ案件への新しい実行は前の実行をキャンセルする。
3. 再計算は Actions → StandFEM model + conditions → Run workflow で main と案件名を選ぶ。GitHub標準CPUのみ。Colab認証とCUは不要。
4. Summary で結果とジョブの成功を確認。Artifact に比較CSV、各ねじ反力、接触圧、収束履歴、部品情報、設定とソルバーの識別情報を7日保存。失敗時は途中結果が含まれる場合がある。結果を恒久保存する場合は期限内に取得。入力と解析コードはGitで管理する。

## 条件ファイル

```yaml
mesh: A
material: orthotropic
preload_N: 100
retained: [1, 0.30]
permanent_N: 100
diameter_mm: 100
loads: [front1000, LC11]
```

|項目|意味|
|---|---|
|mesh|A、B、C。木部/金具/穴の目標mmは36/8/3.8、29/6.5/3、22/5/2.2。大規模条件のメモリは未保証|
|material|orthotropic または isotropic。鋼材は等方性|
|preload_N|10〜500 Nの等価短縮量設定。平衡後の軸力は異なる|
|retained|初期荷重前の48本平均を基準とする残存率。0.1〜1。初期状態は必ず計算し、低下時は平均を合わせてから短縮量を固定|
|permanent_N|0〜3000 N。自重に加える持続全面荷重|
|diameter_mm|30〜250 mm。円形荷重径。端で天板平面からはみ出すケースに注意|
|loads|center1000、front500、uniform400、offset300、corner1000のように種類と整数Nを連結。LC11は全面400 N＋前縁500 N。1〜12ケース、鉛直のみ|

## モデルの範囲と判定

D425/D426型の解析用STEP。木板4枚＋金具8枚の12ソリッド、幅700・奥行450・木板30 mm、Z=150〜850、側板10°、金具厚6、同形状の各脚に皿穴3個。上側曲げ基準X=±320、下側±207.150732 mm。前方はY負。原点と方向を維持する。ねじ・ナットの実体を含む製作用STEPは対象外。皿径・通し径はM5が10/5.5、M6が12/6.6。部品は体積と重心、ねじ位置は皿穴の円から推定。寸法・材質・部品種のすべてを自動判別する機能はない。取込後に parts.json と manifest.json を確認する。

底面固定、面圧ばね、引張専用の等価ねじ、座面せん断上限付き。D425のねじ則を共用。M6の製品別強度、摩擦接触の実履歴、疲労寿命や安全性は判定しない。力残差0.05 N未満、モーメント残差1 N mm未満、拘束面変位1e−7 mm未満、正の要素ヤコビアン、平均締結力の目標差0.003 N未満を検査。解析用エンジンは [ea88712](https://github.com/MesiTaberu/fusion-calculix/tree/ea887129ce456007af5edaf59225b005dccf0d0e) に固定。OSや依存パッケージは更新され得る。全体解析と局所GPU探索は別のワークフロー。

再現時は同じコミットの入力、エンジン、ソルバー版を照合。エンジンのキャッシュキーには形状・メッシュ設定・Gmshバージョンを含める。解析結果は都度再計算する。