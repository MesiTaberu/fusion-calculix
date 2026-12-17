---
name: calculix-preprocessing
description: 材料・荷重・拘束をINPに変換ときに使う。fusion-calculix プロジェクト向け。
---

# 材料・荷重・拘束をINPに変換

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。NumPy、config/*.yaml、mesh.npz
3. 次のコマンドを実行する。

```sh
python -m src.deck coarse
```

4. 出力は results/coarse/minimal/main.inp。Loadface面積と重力単位を確認。空集合は軸、原点、部品名を修正。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
