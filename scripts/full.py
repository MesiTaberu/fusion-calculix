"""Run from project root as python -m scripts.full."""

from src.pipeline import process
from src.deck import deck
from src.solve import run
from src.post import post
from src.connect import build, iterate, read
from src.study import study
from src.validate import main
from pathlib import Path
import shutil

for level in ("coarse", "medium", "fine"):
    process("all", level)
    for case in ["LC02", "LC04", "LC03"] if level == "fine" else ["LC02", "LC04"]:
        target = build(level, case)
        iterate(target)
        read(target)
    if level != "coarse":
        target = build(level, "LC04", True)
        iterate(target)
        read(target)
run(deck("coarse", True))
post("coarse", True)
Path("results/ortho").mkdir(exist_ok=True)
shutil.copyfile("results/coarse/mesh.npz", "results/ortho/mesh.npz")
run(deck("ortho", ortho=True))
post("ortho")
study()
main()
