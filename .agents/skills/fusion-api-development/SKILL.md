---
name: fusion-api-development
description: Fusion StandFEMアドインの開発・配備ときに使う。fusion-calculix プロジェクト向け。
---

# Fusion StandFEMアドインの開発・配備

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。adsk.core、adsk.fusion、fusion_addin/StandFEM.py
3. 次のコマンドを実行する。

```sh
powershell -File scripts/install.ps1
```

4. 出力は ユーザーAddIns内のStandFEM。Fusionで3メニューを登録し停止時に解除。重複IDなら先に旧インスタンスを停止。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
