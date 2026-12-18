---
name: calculix-postprocessing
description: FRDとDATから統計量とVTUを作るときに使う。fusion-calculix プロジェクト向け。
---

# FRDとDATから統計量とVTUを作る

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。src.post.frd、src.post.dat、ccx ASCII出力
3. 次のコマンドを実行する。

```sh
python -m src.post coarse
```

4. 出力は summary.csv、balance.csv、ケースNPZ。FRD変位差1e-5 mmを確認。桁や列順の違いはヘッダと要素タイプを照合。VTUは python -m src.view --folder results/coarse/minimal --save。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。

v03では fem-result-comparison も参照。python -m scripts.baseline を実行。同一ケース・分割・接合の comparison.csv を読み、収束率と評価対象外の項目を併記する。
