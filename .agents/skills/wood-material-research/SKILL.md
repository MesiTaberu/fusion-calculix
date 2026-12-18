---
name: wood-material-research
description: StandFEM の木材物性をメーカー仕様、木材ハンドブック、論文から更新し、測定条件と不確かさを材料台帳に記録するときに使う。
---

# 木材定数の確認

1. ルートの AGENTS.md、docs/material_references.md と docs/material_properties.md を読む。購入型番、種、板厚、無垢幅はぎ・集成・化粧芯材の区別、含水率と木取りをメーカー資料で確認する。
2. 原著の荷重軸と横ひずみ方向、LR/LT/RT面、試験片寸法、静的・動的試験、曲げMOEと軸ELの違いを確認する。二次引用は出典、表番号、未確認点を残す。
3. config/material_library.yaml の該当行に単位、URL、資料名、加工・含水条件、推定手法、確度、上下限を記録する。ヤング率とせん断係数はMPa、密度はkg/m³に10⁻¹²を乗じtonne/mm³にする。疑わしい値は確認まで推定として扱い、メーカー公称や保証値に格上げしない。
4. 仮想環境で `python -c "from src.wood import library; print(library().keys())"` と `python -m pytest -q tests/test_wood.py` を実行する。台帳検査や正定値検査に失敗したら軸順、単位、出典へ戻る。
5. 変更点と適用範囲を docs/material_references.md に追記し、係数変更時は同じ形状・荷重・メッシュで再計算する。過去結果と入力のハッシュが違う場合は比較表を再生成する。
