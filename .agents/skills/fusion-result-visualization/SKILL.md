---
name: fusion-result-visualization
description: 解析結果をFusion上で照合ときに使う。fusion-calculix プロジェクト向け。
---

# 解析結果をFusion上で照合

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。PyVista、CustomGraphicsCoordinates、fine/minimalのNPZ
3. 次のコマンドを実行する。

```sh
python -m src.view --save --case LC04
```

4. 出力は LC04.surface.json。Import Resultsで表示し、scale=0で頂点を比較。外形違いは表示を止める。Clear Resultsで解除。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
