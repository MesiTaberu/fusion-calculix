# StandFEM 設計版 01

[固定タグ standfem-archive-01](https://github.com/MesiTaberu/fusion-calculix/tree/standfem-archive-01) ・ [計算データのダウンロード](https://github.com/MesiTaberu/fusion-calculix/releases/tag/standfem-archive-01) ・ [CAD台帳](cad.csv) ・ [計算ジョブ台帳](jobs.csv)

今回のタグは各時点の設計ファイルをまとめたスナップショット。過去の作成時点に遡ってコミットしたものではない。後続版は新しいタグで保存し、このタグは動かさない。

|版・検討|設計と結果|
|---|---|
|初期案・v01|[5°・10°・R40・脚改良前とFusionスクリプト](../../variants/v01)|
|v02|[脚なし・天板40 mm](../../variants/flat)|
|v03|[木板30 mm](../../variants/v03) ・ [板厚と脚長の比較](../../results/brackets)|
|v03 6×100|[金具変更](../../variants/v03_6100)|
|D1〜D6|[金具の面形状・穴配置・比較表](../../results/diamond) ・ [D4](../../variants/d4)|
|D425|[6候補と順位](../../results/D425) ・ [採用候補Y9Q61の図面](../../results/D425/Y9Q61/print)|
|D425 採用候補|[108部品組立STEPと解析用12部品](../../variants/d425) ・ [非線形解析](../results/d425/README.md)|

D425のネイティブF3Dは未取得。D4などのSTEP取込由来のF3Dには元の設計履歴がない。候補フォルダのF3Dには共通の基準モデルも含まれる。計算形状の特定には台帳のSTEPとSHA-256を使う。図面、未収束計算、過去の比較案を含み、製作承認や安全確認を示すものではない。

## 必要なファイルを選ぶ

- Fusion表示用は `StandFEM-D425.zip`。中央、複合、右手前のせん断制限前後の4ケースを収録。既存の配布用ZIPは `exports.zip`。
- ジョブ台帳の geometry または job で検索し、archives 欄の全ファイルを取得する。分割はファイル単位のため1ジョブが複数ファイルにまたがる場合がある。jobs-selected425 は採用版、jobs-D425 は候補比較用。
- 全体ばね反復は cache-d425、面接触は cache-native425、メッシュは cache-meshes、局所試験は coupons。studies は旧 results、baseline-export は variants・models・out の計算記録。内部ファイルの一覧は files.csv.gz。
- 実行環境、外部ツール、個人パスを含む試行ログ2本は対象外。ジョブの geometry.yaml 内のCADパスは保存時にリポジトリ基準の相対パスに変換済み。各ジョブの当時のコードはハッシュで記録され、全ての時点のソース復元を保証しない。

## 検証と復元

固定タグをチェックアウトし Python 3.12 でリポジトリ直下から実行する。ダウンロード先を assets とし、復元先には未作成のディレクトリを使う。

```sh
python scripts/restore_archive.py
python -m pip install zstandard
python scripts/restore_archive.py --source assets --target recovered
```

最初のコマンドはCADと85件のSTEP参照を検証する。復元時はダウンロード済みのファイルのみを[SHA-256一覧](SHA256SUMS.txt)と照合し、tar.zstを展開する。ZIPはそのままコピーする。既存モデルへの自動上書きは行わない。
