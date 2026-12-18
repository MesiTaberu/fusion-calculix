---
name: fusion-model-inspection
description: Fusionの部品寸法・重心とSTEPを照合ときに使う。fusion-calculix プロジェクト向け。
---

# Fusionの部品寸法・重心とSTEPを照合

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。Fusion ExportManager、BRepBody、cad/parts.json
3. 次のコマンドを実行する。

```sh
python -c "from src.validate import inventory;inventory()"
```

4. 出力は docs/inventory.csv。体積はcm³から1000倍。16部品と21.566 kgを照合し、同名ボディは改名して再出力。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。

v03では fusion-parametric-variant も参照。scripts/fusion_v03.py で別ドキュメントに読み込み、12部品・干渉・最小面を検査。docs/v03_design.md と parts.json を照合する。
