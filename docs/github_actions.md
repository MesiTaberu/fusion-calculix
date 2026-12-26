# iPhoneからの実行

## 共通解析

[標準のデスク](https://github.com/MesiTaberu/furniture-fem/actions/workflows/desk.yml) または [D430 などの接合部](https://github.com/MesiTaberu/furniture-fem/actions/workflows/joints.yml) → **Run workflow** → **main**。共通側の非公開リポジトリに書込権限のあるアカウントを使用します。結果とログもそちらで開きます。非公開画面は権限がなければ 404 になります。

GitHub CLI で `gh auth login` 済みならこのフォルダからも起動できます。送るのは実行条件のみ。手元の変更はアップロードされません。

```sh
python run_fem.py desk backend=colab variant=v03 mesh=coarse loadcases=LC04
python run_fem.py joints backend=colab model=D430std
python run_fem.py check mode=usage
```

`--dry-run` で送信先と条件を表示。`python run_fem.py joints --web` で手動画面を開きます。Colab に限定するなら `backend=colab-only`。通常の `colab` は開始前に利用できない場合だけ GitHub CPU を使います。既定では保有 CU があると Colab の割り当てを見送ります。`backend=colab-prepaid` はその実行に限り保有 CU での計算を許可し、Colab が使えない場合は中止します。実行した計算機は Summary と `backend.json` に記録されます。入力、エンジンの固定版は `request.json` を参照してください。認証は共通側の [設定手順](https://github.com/MesiTaberu/furniture-fem#colab) に従います。この起動方法で公開側に認証を登録する必要はありません。

## このリポジトリ内の従来の実行

[Actions](https://github.com/MesiTaberu/fusion-calculix/actions) をSafariで開き、書込権限のあるアカウントでログインする。Run workflowが見えない場合はデスクトップ用Webサイトを開く。

1. [FEM analysis](https://github.com/MesiTaberu/fusion-calculix/actions/workflows/fem-analysis.yml) または [FEM study](https://github.com/MesiTaberu/fusion-calculix/actions/workflows/fem-study.yml) → Run workflow → main。
2. 最初は backend=github、variant=v03、mesh=coarse、material=orthotropic、connection=fixed、loadcases=LC04、study=standard、detailをオフ、days=1で確認する。複数ケースはcustomを選択して入力欄に LC02,LC04,LC06 と記入する。allは基本7ケース。追加ケースはLC08〜LC11を明示する。
3. 全モデル比較はvariant=all、material=both、connection=fixed、loadcases=all。接合詳細を含める場合はconnection=bothにする。収束はstudy=convergence、感度はstudy=sensitivity。大規模なfullは計算時間と空き容量を確認して選択する。
4. 実行詳細のSummaryで実行先、警告、解析値を確認する。自動処理が成功していても設計基準を満たすとは限らない。ArtifactsのreportからHTMLと同階層の画像を一緒に展開する。fusionはアドイン用、detailは生データ用。保持期間は1・3・7日。圧縮率はリポジトリ変数FEM_COMPRESSIONで0〜9、初期6。
5. backend=localを選択するとSummaryにローカル再現コマンドだけが表示され、解析は実行しない。公開リポジトリの未信頼コードが個人PCに到達しないよう自己ホストランナーを要求しない。

GitHub CLIからの同等の起動例

```sh
gh workflow run fem-analysis.yml -R MesiTaberu/fusion-calculix --ref main -f backend=github -f variant=v03 -f mesh=coarse -f material=orthotropic -f connection=fixed -f loadcases=custom -f custom=LC02,LC04 -f study=standard
```

[検証ワークフロー](../.github/workflows/fem-validation.yml) はpushとPRでpytest、YAML、梁、v02の細分割回帰解析を実行する。PRではColab資格情報を使用しない。mainのCAD・設定・解析コードの変更は [解析ワークフロー](../.github/workflows/fem-analysis.yml) を起動する。変更が一方のモデルに限定される場合はそのモデルだけを選び、共有部変更時は両方で粗分割のLC02・LC04を実行する。連続のpushは先行処理を中止する。[比較ワークフロー](../.github/workflows/fem-study.yml) は手動専用で共通解析ワークフローを再利用する。入力制約とイベントは [GitHub Actions 構文](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) を参照。
