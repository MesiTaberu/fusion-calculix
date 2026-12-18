# StandFEM 開発規約

- 作業場所はこのフォルダ。README.md と docs/report.md を読む。基準STEPと親フォルダの設計を上書きしない。大規模な節点・要素・場はPython内に保ち、外には集計値、ログ末尾、比較表を返す。
- mm、N、MPa、tonne、s。重力9810。Fusionのcmは読込時10倍、表示時0.1倍。変形倍率を色の値に掛けない。座標系は加工せず保持する。
- 解析入力はconfigに集約する。形状照合、メッシュ、分割デッキ、実行、読取、試験はsrcで独立させる。FusionにNumPyやVTKを入れず外部プロセスで実行。Notebookではロジックを複製しない。
- 検証は python -m src.beam、python -m src.pipeline all coarse、python -m pytest -q。変更範囲により python -m scripts.full。再配布前に python -m scripts.notebook。Fusionは実機の一時グループで照合して解除する。
- 質量、荷重・反力、モーメント、接触状態、負の反力、頂点順、誤差を保存。FRD平均とDAT積分点を区別する。独自ケースを規格試験扱いにしない。未検証の締結値で安全や加工寸法を断定しない。
- ソルバー異常終了、未収束、照合不一致を無視しない。大容量結果・環境・ダウンロードしたバイナリはGit管理外。サンプルINPと要約だけを追跡する。

## v03
variants/flatを保存し、新仕様はvariants/v03に置く。src.matrixを入口とし、材料台帳はconfig/material_library.yaml。scripts.baselineで比較を更新し、docs/validation.mdの許容差を確認する。公開用には認証情報・環境パス・生データを除外する。
