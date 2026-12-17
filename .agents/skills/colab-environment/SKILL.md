---
name: colab-environment
description: 依存関係を確認しColabノートを再生成ときに使う。fusion-calculix プロジェクト向け。
---

# 依存関係を確認しColabノートを再生成

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。nbformat、colab.zip、scripts/notebook.py
3. 次のコマンドを実行する。

```sh
python -m scripts.notebook
```

4. 出力は notebooks/colab_analysis.ipynb。配布前に同梱CADを確認。Drive不足時はuse_drive=Falseで対話実行し、再開には同一ハッシュのケースを利用。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
