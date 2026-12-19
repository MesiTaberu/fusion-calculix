# 再現と表示

リポジトリ直下で requirements.txt と CalculiX ccx を導入し、Python環境から実行。保存値のソルバーは2.24。同一水準で並行生成しない。

```sh
python -m pytest -q
python -m scripts.d425_ci A LC04
python -m src.d425_nl A tighten equilibrium gravity LC04 unload LC11 LC05 LC05_slack
python -m src.d425_nl A LC04_base LC04_curve
python -m src.d425_nl B LC04
python -m src.d425_nl C LC04
python -m scripts.d425_adapt
python -m scripts.d425_series
python -m scripts.d425_cap
python -m scripts.d425_balance
python -m scripts.d425_tolerance
python -m scripts.seat425_vv
python -m scripts.insert425_vv
python -m scripts.d425_report
```

全体集計は全水準のローカル計算キャッシュが必要。単独実行は最初のCI用コマンドで out/d425 にレポートとZIPを生成。GitHub Actions の fem-vv は専用ブランチへのpushで A・J1・LC04 を実行。手動実行には既定ブランチへのワークフロー反映が必要。d425、github、J1、A、LC04を指定。全非線形検証はローカル用。

面接触はAの締結後に下記を実行。各方式の完了時にDATを保存。集計には対応するFRDも必要で、過去の別環境の native_*.txt と混在させない。

```sh
export CCX_TIMEOUT=5400
for m in penalty penalty3d mortarc4 penaltyc4 mortardry0c4 penaltydry0c4 mortarhardc4 mortarharddry0c4 penaltyharddry0c4 mortarreversec4 penaltyreversec4 mortar3d; do
  python -m src.native425 "$m"
done
python -m scripts.native425_check
```

FusionではD425の部品名・位置を保持したモデルを開き、更新したStandFEMでCI結果のZIPを読み込む。表示対象は解析12部品。締結部品の応力を補間表示しない。ファイル照合と実際のFusion画面の描画確認は別工程。
