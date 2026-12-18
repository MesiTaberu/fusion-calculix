---
name: orthotropic-material-validation
description: StandFEM の木目方向、直交異方性定数と CalculiX の C3D10 入力順序を単一要素試験で検証するときに使う。
---

# 直交異方性の検証

- ルートの AGENTS.md と docs/material_properties.md を読む。入力は config/material_library.yaml と対象モデルの config/geometry.yaml。Python の src.wood.apply、axes、compliance と CalculiX を用いる。
- L は木目、R は半径、T は L×R。swap_rt は右手系を保ってRとTの役割を交換する。各軸の長さ、直交性、行列式+1、相反関係、コンプライアンスの正定値性を確認する。
- プロジェクト直下から仮想環境の `python -m pytest -q tests/test_wood.py` を実行する。各樹種でL/R/T引張とLR/LT/RT純せん断の計12荷重を計算し、変位由来のひずみと解析解を比較する。
- 失敗時は solver.log、materials.inp の EL ER ET νLR νLT νRT GLR GLT と次行GRT、orientations.inp のLとR、工学せん断ひずみの係数2を確認する。固定境界や公差で異常を隠さない。
- 試験結果と未同定定数を分けて記録する。出典は docs/material_references.md と CalculiX 公式マニュアル https://www.dhondt.de/ccx_2.24.pdf 。
