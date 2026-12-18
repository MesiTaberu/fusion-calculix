---
name: fem-github-actions
description: StandFEMのActions検証・解析・スタディを運用する場合に使う。対象はfusion-calculix。
---

1. AGENTS.md と docs/cicd.md、variantsのモデル指定を確認する。
2. docs/github_actions.md を読み、workflow_dispatchの手動入力と変更範囲を確認。PRに資格情報を渡さない。GitHubのランナーと保持日数を確認し、終了後にJob SummaryとArtifactを照合する。
3. 実行が依頼された場合のみ解析コードと設定を入力して次を実行する。

```sh
gh workflow run fem-analysis.yml -R MesiTaberu/fusion-calculix --ref main -f backend=github -f loadcases=LC04
```

4. backend.jsonとrun_manifest.jsonで実行先、入力SHA、実行結果を確認する。report.md、summary.csv、validation.jsonの残差と未評価を区別する。失敗時はログ末尾を確認し、無料枠の再試行ループを作らない。
