---
name: fem-model-validation
description: 梁・釣合い・メッシュ検証ときに使う。fusion-calculix プロジェクト向け。
---

# 梁・釣合い・メッシュ検証

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。pytest、src.beam、モデル入力、試験結果
3. 次のコマンドを実行する。

```sh
python -m pytest -q
```

4. 出力は テストログとdocs/beams.json（python -m src.beamで生成）。梁差3％未満とモーメント残差0.1 N mm未満を確認。負の接地反力は成立性を再判定。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。

v03では calculix-regression-test も参照。python -m pytest -q と python -m src.matrix --variant v02 --mesh fine --material isotropic を実行。docs/validation.md に従い top_norm と積分点応力を確認する。
