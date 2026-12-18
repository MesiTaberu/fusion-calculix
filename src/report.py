"""Audit solver output independently from provisional service limits."""

import json, os, time, datetime
from pathlib import Path
import pandas as pd
import markdown
from .jobs import variant, CACHE
from .figures import render

NA = "NOT EVALUATED"


def audit(r, ref):
    checks = dict(
        force_error=0.01,
        moment_error=1,
        floor_error=1e-8,
        frd_error=max(1e-6, r["max_norm"] * 1e-5),
        load_force_error=0.001,
        contact_error=1e-5,
        max_vol_error_pct=2,
    )
    failed = [k for k, t in checks.items() if abs(r.get(k, 0)) > t]
    if r["min_sicn"] <= 0 or not r["floor_nodes"]:
        failed.append("mesh")
    reg = {}
    if (
        r["variant"] == "v02"
        and r["material"] == "isotropic"
        and r["mesh"] == "fine"
        and r["study_id"] == "base"
        and r["case"] in ref.index
    ):
        for k, col, tol in (
            [("top_norm", "max_norm", 0.05), ("steel_ip_vm", "steel_ip_vm", 0.25)]
            if r["connection"] == "fixed"
            else [("uz_abs", "joint_uz_mm", 0.1)]
        ):
            target = ref.loc[r["case"], col]
            if pd.notna(target):
                reg[k] = 100 * (r[k] / target - 1)
                if abs(reg[k]) > 100 * tol:
                    failed.append(k)
    normal = r["case"] in ("LC02", "LC03")
    r.update(
        solver_status="PASS",
        validation=(
            "FAIL" if failed else ("WARNING" if r["center_error"] > 1 else "PASS")
        ),
        displacement=(
            "FAIL" if r["max_norm"] > 3 or normal and r["top_norm"] > 1 else "PASS"
        ),
        angle=("FAIL" if r["rotation_deg"] > 0.1 else "PASS") if normal else NA,
        steel="FAIL" if r["steel_sf"] < 2 else "PASS",
        screw=NA,
    )
    r["design"] = (
        "FAIL" if "FAIL" in (r["displacement"], r["angle"], r["steel"]) else "WARNING"
    )
    return dict(
        case=r["case"],
        job=r["job"],
        connection=r["connection"],
        regression_pct=reg,
        failed=failed,
        status=r["validation"],
    )


def comparisons(rows):
    keys = ["variant", "material", "mesh", "connection", "case", "study_id"]
    metrics = [
        "mass_kg",
        "max_norm",
        "top_norm",
        "steel_ip_vm",
        "pull_N",
        "shear_N",
        "rotation_deg",
    ]
    for a in rows:
        if a["study_id"] != "base":
            continue
        for b in rows:
            diff = [k for k in keys if a[k] != b[k]]
            if not diff or "case" in diff:
                continue
            if len(diff) > 1 and not (
                diff == ["variant", "material"]
                and a["material"] == "isotropic"
                and b["material"] == "orthotropic"
            ):
                continue
            k = diff[0]
            if k == "mesh":
                if (a[k], b[k]) not in [("coarse", "medium"), ("medium", "fine")]:
                    continue
            elif k != "study_id" and a[k] >= b[k]:
                continue
            for f in metrics:
                if f in a and f in b:
                    yield dict(
                        change="+".join(diff),
                        metric=f,
                        before="/".join(a[i] for i in keys),
                        after="/".join(b[i] for i in keys),
                        value_a=a[f],
                        value_b=b[f],
                        delta=b[f] - a[f],
                        pct=100 * (b[f] / a[f] - 1) if a[f] else None,
                    )


def publish(rows, out, start):
    out.mkdir(exist_ok=True, parents=True)
    ref = pd.read_csv(variant("v02") / "summary.csv", index_col="case")
    checks = [audit(r, ref) for r in rows]
    d = pd.DataFrame(rows).drop(columns=["folder"])
    d.to_csv(out / "summary.csv", index=False)
    cmp = pd.DataFrame(
        comparisons(rows),
        columns=[
            "change",
            "metric",
            "before",
            "after",
            "value_a",
            "value_b",
            "delta",
            "pct",
        ],
    )
    cmp.to_csv(out / "comparison.csv", index=False)
    cmp[cmp.change == "mesh"].to_csv(out / "convergence.csv", index=False)
    render(rows, out)
    backend = os.getenv("FEM_BACKEND", "local")
    commit = os.getenv("GITHUB_SHA", "local")
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    elapsed = time.monotonic() - start
    jobs = {
        j: json.loads((CACHE / "jobs" / j / "input.json").read_text())
        for j in d.job.unique()
    }
    for filename, obj in [
        ("validation", checks),
        (
            "run_manifest",
            dict(commit=commit, backend=backend, utc=stamp, seconds=elapsed, jobs=jobs),
        ),
    ]:
        (out / (filename + ".json")).write_text(
            json.dumps(obj, indent=2, allow_nan=False)
        )
    lines = [
        "# StandFEM 解析結果",
        f'{stamp} UTC · {backend} · {commit} · CalculiX {rows[0]["solver"]}',
        f"底面 Z=150 mm、並進全固定。自重込み。{len(rows)} ケース、今回 {elapsed:.1f} 秒、ccx 最大記録 {d.peak_mib.max():.1f} MiB。",
        "## モデルと計算規模",
        "|モデル / 材料 / 分割 / 接合|節点|要素|自由度（拘束前）|kg|重心 mm|計算秒|MiB|",
        "|---|---:|---:|---:|---:|---|---:|---:|",
    ]

    def name(r):
        return "/".join(
            r[k] for k in ["variant", "material", "mesh", "connection", "study_id"]
        )

    for r in d.drop_duplicates(["job", "connection"]).to_dict("records"):
        lines.append(
            f"|{name(r)}|{r['nodes']}|{r['elements']}|{r['dof']}|{r['mass_kg']:.3f}|{r['cg_x']:.2f}, {r['cg_y']:.2f}, {r['cg_z']:.2f}|{r['seconds']:.1f}|{r['peak_mib']:.1f}|"
        )
    lines += [
        "",
        "計算秒は初回計算時の代表ジョブ。接合詳細のメモリは最終反復の値。",
        "## 荷重別判定",
        "全ケースでソルバー正常終了。数値検証と設計判定を区別した。通常使用は LC02・03 と仮定。ねじ耐力は全件 NOT EVALUATED のため暫定適合は WARNING。降伏後の応力と変形量は線形外挿。",
        "|モデル|荷重|合成 mm|鉛直|水平|中央Z|回転 °|鋼 MPa|安全率|引抜 N|せん断 N|圧 MPa|残差 N|残差 Nmm|反復|検証|設計|",
        "|---|---|" + 14 * "---:|" + "---|",
    ]
    for r in rows:
        fields = "max_norm vertical_mm horizontal_mm center_z rotation_deg steel_ip_vm steel_sf pull_N shear_N pressure force_error moment_error iterations".split()
        lines.append(
            "|"
            + "|".join(
                [name(r), r["case"]]
                + [f"{r[k]:.5g}" if k in r else NA for k in fields]
                + [r["validation"], r["design"]]
            )
            + "|"
        )
    lines += [
        "",
        "## 同条件の板厚比較",
        "差分は v03 − v02。全組合せと収束率は comparison.csv と convergence.csv を参照。",
        "|v02 条件|量|v02|v03|差|変化 %|",
        "|---|---|---:|---:|---:|---:|",
    ]
    for t in cmp[cmp.change == "variant"].itertuples():
        lines.append(
            f"|{t.before}|{t.metric}|{t.value_a:.5g}|{t.value_b:.5g}|{t.delta:.4g}|{t.pct:.3g}|"
        )
    if not (cmp.change == "variant").any():
        lines.append("|対象ペアなし|NOT EVALUATED|||||")
    md = "\n".join(
        ("\n" if i and t.startswith("|") and not lines[i - 1].startswith("|") else "")
        + t
        for i, t in enumerate(lines)
    )
    (out / "report.md").write_text(md, encoding="utf8")
    md += "\n\n" + "\n\n".join(
        f"![{p.stem}](contour_images/{p.name})"
        for p in sorted((out / "contour_images").glob("*.png"))
    )
    (out / "report.html").write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><title>StandFEM</title><style>body{font:15px system-ui;color:#163249;margin:3%}table{border-collapse:collapse}th,td{padding:6px;border-bottom:1px solid #bfd6da}th{background:#ddefef}img{max-width:95%}</style>'
        + markdown.markdown(md, extensions=["tables"])
        + "</html>",
        encoding="utf8",
    )
    if any(c["failed"] for c in checks):
        raise ValueError([c for c in checks if c["failed"]])
