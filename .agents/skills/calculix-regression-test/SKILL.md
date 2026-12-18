---
name: calculix-regression-test
description: CalculiXの変更を検証する場合
---

python -m pytest -q と python -m src.matrix --variant v02 --mesh fine --material isotropic を実行。docs/validation.md に従い top_norm と積分点応力を確認する。
