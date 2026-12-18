---
name: colab-cli-execution
description: Google Colab CLIの標準CPUでStandFEMを単発実行する場合に使う。対象はfusion-calculix。
---

1. AGENTS.md と docs/cicd.md、variantsのモデル指定を確認する。
2. docs/colab_cli_setup.md を読み、CLI version、ADC usage、有料残高と使用率ゼロを確認。認証失敗時は本人ログインを案内しシークレットを表示しない。終了時に専用セッションの解放を確認。
3. 実行が依頼された場合のみ解析コードと設定を入力して次を実行する。

```sh
python -m scripts.dispatch --backend colab --variant v03 --loadcases LC04
```

4. backend.jsonとrun_manifest.jsonで実行先、入力SHA、実行結果を確認する。report.md、summary.csv、validation.jsonの残差と未評価を区別する。失敗時はログ末尾を確認し、無料枠の再試行ループを作らない。
