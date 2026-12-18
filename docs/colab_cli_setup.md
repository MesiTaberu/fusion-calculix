# Google Colab CLI の初期設定

## 事前確認

[公式CLI](https://github.com/googlecolab/google-colab-cli) と [Googleの導入記事](https://developers.googleblog.com/introducing-the-google-colab-cli/) を確認した。公式対応OSはLinuxとmacOS。WindowsではWSL2 Ubuntu等のLinux環境を使う。このPCの隔離環境でPyPI版 google-colab-cli 0.8.1を導入し、`colab version` とヘルプを確認した。`colab --auth adc usage` は有効なADCを確認できず、CLIでの実VM割当、課金有無、遠隔の実計算と回収は未検証。以前のブラウザ版ColabのCPU試験はCLIの認証を保証しない。

[利用条件とリソース制限](https://research.google.com/colaboratory/faq.html) により、無料ランタイムの供給量と継続時間には保証がない。公式CLIにスクリプト実行機能はあるが、個人向け無料枠での常時無人運転が許可・保証されるとは判断しない。ここでは手動操作から単発で試す。常駐、活動偽装、割当失敗時の再試行、有料VMへの昇格は行わない。

## 初回ログイン

Python 3.12以上で次を実行する。Google Cloud CLIが必要。ブラウザでの本人ログインはユーザーが行う。公式のADC例に沿ったスコープは広いため、クラウド資産に権限のない専用アカウントを推奨する。サービスアカウントやGitHub OIDCだけで個人ランタイムを取得できるとは想定しない。

```sh
python -m pip install google-colab-cli==0.8.1
colab version
gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
colab --auth adc usage
colab --auth adc sessions
python -m scripts.dispatch --backend colab --variant v03 --mesh coarse --material orthotropic --connection fixed --loadcases LC04
```

CLI既定のoauth2とADCは別の認証方式。自動経路には明示的にADCを使う。`colab auth` は稼働中VMからGCPへの認証用。単一スクリプトには `colab run` の自動解放も使える。複数ファイルと結果ZIPのため、ここでは名前付きセッションと `exec` を選んだ。

## GitHubからの任意操作

1. GitHubの Settings → Environments で `colab-fem` を開き、mainのみに限定して承認者を設定する。信頼済みのコードだけで実行する。
2. 必要な場合だけ、専用ユーザーのADCファイルの内容をEnvironment Secret `COLAB_ADC_JSON` に設定する。[GitHub Secrets の注意点](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets) に従い、ファイルや値をリポジトリ・Issue・チャット・ログに貼らない。既定は未設定で動作する。外部プロバイダを実行可能な構成やサービスアカウント鍵は受け取らない。
3. Actions の手動実行で backend=colab を選ぶ。CLI出力は資格情報漏れを避け表示しない。認証情報は一時ディレクトリに置き、権限600にして最後に削除する。送信ファイルはSTEP、parts.json、設定、基準集計、Pythonソースとrequirementsの許可リスト。Colabへの秘密情報転送はない。
4. 出力のbackend.jsonで実行先を見る。ADCの期限切れ、失効、API拒否はusage段階の失敗として表示する。再ログインしてSecretを更新する。不要になった認証は `gcloud auth application-default revoke` とSecret削除で取り消す。

`usage` で有料残高と使用率がともに表示上ゼロの場合だけ `new -s` で標準CPU・標準RAMを要求し、upload → exec -f → download → stop の順で進む。無料割当の確定は実際の割当時だけ。実行中の例外ではfinallyで解放を試みる。ランナーの強制停止や接続断では、Google側のセッション管理画面で残存VMを終了する。既存の [対話型Notebook](../notebooks/colab_analysis.ipynb) は従来モデル用に保持する。
