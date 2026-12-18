"""Remote and local orchestration. Local routing never opens a runner on a public repo."""

import os, sys, subprocess, shutil, tempfile, argparse
from pathlib import Path
from scripts.dispatch import colab


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default="local", choices=["github", "colab", "local"])
    p.add_argument("--mode", default="standard")
    p.add_argument("--joint", default="J1", choices=["J0", "J1", "J2", "J3", "J4"])
    p.add_argument("--mesh", default="F0")
    p.add_argument("--cases", default="LC04")
    a = p.parse_args()
    args = ["--mode", a.mode, "--joint", a.joint, "--mesh", a.mesh, "--cases", a.cases]
    out = Path("out/vv")
    out.mkdir(exist_ok=True, parents=True)
    if os.getenv("GITHUB_ACTIONS") and (
        a.backend == "local" or a.mesh in ["F2", "F3", "F4", "F5"]
    ):
        (out / "vv.md").write_text(
            "ローカル計算待ち。未実行。入力は request.json を参照。", encoding="utf8"
        )
        import json

        (out / "request.json").write_text(json.dumps(args))
        return
    if a.backend == "colab":
        with tempfile.TemporaryDirectory() as d:
            reason = colab(
                Path(d),
                args,
                os.environ.pop("COLAB_ADC_JSON", ""),
                bool(os.getenv("GITHUB_ACTIONS")),
            )
        if not reason:
            return
        print(reason, flush=True)

    def run(module, *flags):
        subprocess.run([sys.executable, "-m", module, *flags], check=True)

    if a.mode in ("contact", "fastener", "submodel", "full_vv") or a.joint in (
        "J2",
        "J3",
        "J4",
    ):
        run("scripts.fastener_vv")
        shutil.copytree("docs/fastener_results", out / "local", dirs_exist_ok=True)
        (out / "vv.md").write_text(
            "締結単体試験。家具全体の解析とは区別する。", encoding="utf8"
        )
        if a.mode not in ("full_vv", "submodel"):
            return
        if a.joint not in ("J0", "J1"):
            args[3] = "J1"
    if a.mode in ("verification", "full_vv"):
        run("scripts.beam_vv")
        shutil.copy("docs/results/beam_vv.csv", out)
    run("src.vv", *args)
    if a.mode in ("high_fidelity", "submodel", "full_vv"):
        import pandas as pd
        from scripts.cut_vv import replay

        d = pd.read_csv(out / "vv.csv")
        r = d[d.case == "LC04"]
        if len(r):
            job = Path(".femcache/jobs") / r.iloc[0].job
            replay(job / "results/fine/joint/LC04").to_csv(out / "cut.csv", index=False)
    if a.mode in ("uncertainty", "full_vv"):
        import pandas as pd

        d = pd.read_csv(out / "vv.csv")
        ids = d.loc[
            (d.case == "LC04")
            & ~d.model.isin(["Nadir-F0", "load-F0", "J1-A", "J1-B", "J1-F1"]),
            "job",
        ].unique()
        run("src.uq_vv", str(out / "uq"), *[".femcache/jobs/" + i for i in ids])


if __name__ == "__main__":
    main()
