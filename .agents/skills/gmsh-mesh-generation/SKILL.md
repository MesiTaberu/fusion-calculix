---
name: gmsh-mesh-generation
description: STEPの整合メッシュを作るときに使う。fusion-calculix プロジェクト向け。
---

# STEPの整合メッシュを作る

1. プロジェクト直下で AGENTS.md と docs/report.md の適用範囲を読む。仮想環境を有効にする。
2. 入力と使用APIを確認する。Gmsh occ.fragment、getElementsByType、config/mesh.yaml
3. 次のコマンドを実行する。

```sh
python -m src.mesh coarse
```

4. 出力は results/coarse/mesh.npz。体積・重心が一致しない場合はmanifestを再取得。minSICN正、全辺中点と節点順を検査。
5. 失敗したケースは完了扱いにしない。エラー行と集計値だけを共有する。参考資料は docs/references.md にある。
