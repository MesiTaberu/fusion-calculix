# OakStand v02 脚なし・底面固定

v01の脚4本を削除した12部品版。比較用にCAD原点を保持し、底面Z=150、上面Z=850 mm。本体高さ700 mm、丸パッド突出量5〜10 mmの想定設置高さ705〜710 mm。パッドは解析対象外。

底板の平坦部401.3545×450 mmの1,625節点はXYZ完全固定。C3D10に節点回転自由度がないので、FLOOR,1,3で6剛体モードを拘束した。全ケースで固定面の節点変位ゼロを確認。浮上・転倒・滑り・パッドの圧縮・床の柔性は評価しない。

summary.csvの uz_abs は完全結合、joint_uz_mmは圧縮接触とネジばねを扱うモデルの天板上面最大絶対鉛直変位。後者はLC02〜04のみ。荷重は全て自重込み。木材・ねじの仮定は従来版と同じ。鋼材応力は完全結合モデルの積分点ピーク。固定面近傍の局所応力で耐力判定しない。

プロジェクト直下からPowerShellで再現する。StandFEMは12部品の名称集合が一致するとこの版を選ぶ。旧版専用の2D骨組と板厚スタディは適用しない。

```powershell
$env:PYTHONPATH="$pwd"
$py="$pwd\.venv\Scripts\python.exe"
Set-Location variants/flat
& $py -m src.pipeline all fine
foreach ($id in 'LC02','LC03','LC04') { & $py -m src.connect fine $id }
& $py verify.py
```
