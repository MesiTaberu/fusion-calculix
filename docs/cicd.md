# 解析ジョブの構成

- [GitHub Actions 手順](github_actions.md)
- [Google Colab CLI の初回認証](colab_cli_setup.md)

自動検証は読み取り専用の標準Ubuntuランナー。変更をmainに反映するとGitHubで軽量解析を行う。手動操作はColabを初期候補とし、認証・利用枠・接続等で実行できなければ同じGitHubランナーに切り替える。ローカルCLIでColabを試した場合は、そのPCで計算する。GitHubから個人PCに接続する設定はない。ローカルで `--backend github` を指定するとRun workflowの案内を表示する。ローカルからGitHubに投入する方法は手順書を参照。

```sh
python -m scripts.dispatch --backend local --variant all --mesh fine --material both --connection fixed --loadcases all --study standard
```

同一のオプションを `src.matrix` に渡す。--detail で詳細出力する。適用条件はconfigとvariantsに保存し、解析環境はrequirementsとソルバーバイナリを参照する。出力はout/。異なる入力に切り替える前に保存したい結果を別の場所にコピーする。

## 再利用と中断対策

Actionsではsetup-pythonのpipキャッシュに加え、.femcache/meshesとjobsを復元する。ジョブ一式が300 MiBを超えた場合はメッシュのみを保存する。使い捨てのLinuxランナー上に限り大きなジョブをRUNNER_TEMPへ退避し、終了時の掃除に任せる。Colabは新規VMで毎回実行しキャッシュを転送しない。GitHubキャッシュは正常終了したジョブで更新されるため、ランナー強制終了時の途中結果の復元は保証されない。ローカルでは前回完了分を再利用する。

再利用はsrc/jobs.pyの入力ハッシュで判定する。材料変更時に形状とメッシュ設定が一致すれば分割を再利用する。荷重ケース集合、材料、境界、締結、ソルバー、解析コードが変われば該当ジョブを再生成する。途中失敗や出力不足のジョブを完了扱いにしない。固定モデルは独立した複数ステップをひとまとめに再実行する場合がある。

## 料金と制限

[GitHubの料金規定](https://docs.github.com/en/billing/concepts/product-billing/github-actions) によると公開リポジトリの標準GitHubホストランナーは計算時間無料。大型ランナー、GPU、高RAM、課金プランはこの設定では選択しない。ArtifactとPackagesには共有のストレージ使用量があり、キャッシュは別にリポジトリごと10 GBの標準枠。圧縮後100 MBを1日保持した場合の月平均は30日換算で約3.3 MB。毎日同量を1日ずつ保存すれば約100 MB。これは見積もりであり、実際の消費はActionsの個別ArtifactとBillingで確認する。確実に追加請求を避けるにはGitHubアカウント側の予算停止設定も確認する。通常のpushは軽量レポートだけを保存する。

課金枠や支払い設定は変更しない。30分や数時間の実行を保証しない。解析ワークフローの上限は180分、CLIの遠隔計算は65分、ローカル側の解析は150分。上限の合算が180分を超えるフォールバックは途中終了し得る。GitHubの実行画面に準備等を含む所要時間、backend.jsonに解析処理区間の秒数を表示する。

## 実行記録

[Push解析](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50218859165) は63秒。[検証](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50263315404) は110秒。[手動実行](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50263329537) は89秒。ColabのADC未設定を検出し、GitHubでv03 coarse LC04を両接合で完了。report 0.39 MB、fusion 1.62 MB、detail 13.81 MB。Fusion実機にこのZIPを直接読み込み、完全結合の最大変位0.41725 mmを確認。保持1日のため期限後は再実行する。

[GitHub料金](https://docs.github.com/en/billing/concepts/product-billing/github-actions)を参照。公開リポジトリの標準ランナーを利用し、詳細保存は通常オフ。容量・キャッシュ・プラン変更と予算設定を確認し、有料ランナーや購入済みColab計算単位を自動利用しない。fullは組合せ数が多く、制限時間内の完走を保証しない。荷重や接合ごとの分割実行を推奨する。
