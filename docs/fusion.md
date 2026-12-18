# Fusion で解析結果を重ねる

PowerShell でプロジェクト直下から `./scripts/install.ps1` を実行し、Fusion の「スクリプトとアドイン」で StandFEM を起動する。プロジェクト移動時は再インストールする。アドイン本体と ci_io.py は標準 Python と adsk のみを使用する。解析側はプロジェクトの .venv と CalculiX が必要。

1. v02 は variants/flat、v03 は variants/v03 の cad にある F3D を開く。
2. Analysis の Export Analysis Package は両モデルの STEP・設定・コードを含む fem.zip をプロジェクト直下に生成する。Open GitHub Actions でジョブ一覧を開ける。Generate Local Analysis は開いている版の直交異方性・完全結合・細メッシュ・基本荷重を外部実行し out/fusion.zip を作成する。ログは各版の results/run.log。
3. Import CI Results で Fusion 用 Artifact ZIP またはローカルの fusion.zip を選ぶ。ZIP 内の metadata.json と同じフォルダの LCxx.surface.json を直接読み、展開しない。ローカル STEP と SHA256 を照合する際、改行 LF/CRLF の違いを許す。Fusion 上の実体は12部品名・各体積・重心・各外形で照合する。STEP 再出力のバイト一致を検査する機能ではない。原点 [0,0,0]、mm、外形も確認する。形状変更後は新しいCADと解析結果の組を準備する。
4. Post の Select CI Result で CAD 版、材料、締結、メッシュ、荷重、試験IDの組を選択する。別の版へ切り替える際は先に対応する F3D をアクティブにする。Subtract で同一節点座標・同一三角形の別結果を選ぶと、各スカラーと変位ベクトルの差を表示する。Umag は大きさ同士の差。メッシュ間の補間は行わない。
5. Contour の Range low / high に固定上下限を指定する。範囲外は端色となり、両欄を空にすると自動範囲に戻る。Scale 0 は原形、1 は実寸。Maximum / Minimum は全表面の極値と節点IDを示す。Clear Results で消去する。

レポート画像は最大合成変位の共通上限と同じ視点・倍率を使い、LC04 があれば優先する。鋼材画像は表面を含む各要素の積分点最大値で、Fusion の平均節点応力とは異なる。ネジ分布は曲げ部から先端に向かう順である。
