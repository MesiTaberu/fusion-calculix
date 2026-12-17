---
name: calculix-solver
description: CalculiXジョブ実行と障害復旧ときに使う。fusion-calculix プロジェクト向け。
---

# CalculiXジョブ実行と障害復旧

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。ccx、psutil、main.inp
3. 次のコマンドを実行する。

```sh
python -m src.solve results/coarse/minimal
```

4. 出力は solver.log、done.json、main.dat。Job finishedとSTAの最終ステップを確認。特異行列なら結合と支持ランクを確認。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
