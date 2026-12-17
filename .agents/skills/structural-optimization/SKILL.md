---
name: structural-optimization
description: 接合部の一因子感度を比較ときに使う。fusion-calculix プロジェクト向け。
---

# 接合部の一因子感度を比較

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。SciPy、config/study.yaml
3. 次のコマンドを実行する。

```sh
python -m src.study
```

4. 出力は results/study.csv、screws.csv。接触残差と条件付きの比較を確認。未収束時は刻みと接触初期状態を調べる。未同定の耐力を推定しない。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
