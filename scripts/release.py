"""Build the local report and distribution archive. Requires markdown."""

from pathlib import Path
import markdown, zipfile, base64

D = Path("docs")
body = markdown.markdown(
    (D / "report.md").read_text(encoding="utf8"), extensions=["tables"]
)
for asset in ["joint.png", "convergence.png"]:
    body = body.replace(
        'src="' + asset + '"',
        'src="data:image/png;base64,'
        + base64.b64encode((D / asset).read_bytes()).decode()
        + '"',
    )
body = body.replace("references.md", "references.html")
style = """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:"Yu Gothic UI",Meiryo,sans-serif;max-width:990px;margin:auto;padding:4vw;background:#fafaf7;color:#213337;font-size:16px;line-height:1.9}
h1{font-size:clamp(24px,3vw,37px);line-height:1.4;color:#143e40;margin:.4em 0 1em}
h2{margin:2em 0 .4em;font-size:1.38em;color:#185653;border-top:1px solid #b8cbc6;padding-top:.8em}
a{color:#00665b}strong{background:#f8edce;padding:3px}table{display:block;overflow:auto;border-spacing:0;font-size:.92em;line-height:1.6;font-variant-numeric:tabular-nums}td,th{padding:9px 13px;border-bottom:1px solid #cddcd6;white-space:nowrap}th{background:#164c4a;color:white}td{background:white}tr:nth-child(even) td{background:#eaf2f0}img{width:100%;max-width:810px;margin:1em auto;display:block}header{letter-spacing:.12em;font-weight:bold;color:#227469;font-size:.8em}nav{font-size:.90em;display:flex;flex-wrap:wrap;gap:1em}li{margin-bottom:.9em}
@media print{body{font-size:10pt;padding:0}h2{break-after:avoid}img,table{break-inside:avoid}td,th{padding:3px 5px}nav{display:none}}
</style>"""
head = (
    '<!doctype html><html lang="ja"><head>'
    + style
    + "<title>StandFEM | OakStand</title></head><body><header>STAND FEM &nbsp; / &nbsp; 01 &nbsp; · &nbsp; OAKSTAND</header>"
)
for name, content in [
    ("report", body),
    ("references", markdown.markdown((D / "references.md").read_text(encoding="utf8"))),
]:
    nav = '<nav><a href="report.html">解析結果</a><a href="references.html">出典・検証環境</a><a href="summary.csv">7荷重</a><a href="balance.csv">釣合い</a><a href="study.csv">比較表</a></nav>'
    (D / (name + ".html")).write_text(
        head + nav + content + "</body></html>", encoding="utf8"
    )
with zipfile.ZipFile("StandFEM.zip", "w", compression=8, compresslevel=4) as z:
    for top in [
        ".agents",
        "cad",
        "config",
        "docs",
        "fusion_addin",
        "notebooks",
        "scripts",
        "src",
        "tests",
        "models",
        "results",
    ]:
        for path in Path(top).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if top == "models" and path.suffix != ".inp":
                continue
            if top == "results":
                if (
                    path.suffix in [".csv", ".inp", ".json", ".sta", ".cvg", ".log"]
                    and "cases" not in path.parts
                    and not path.name.endswith(".surface.json")
                ):
                    pass
                elif path.parts[1] == "fine" and (
                    path.name == "mesh.npz"
                    or path.parts[2] == "minimal"
                    and path.suffix in [".npz", ".vtu", ".png", ".json"]
                    or path.parts[2:4] == ("joint", "LC04")
                ):
                    pass
                else:
                    continue
            z.write(path)
    for path in ["requirements.txt", "README.md", "AGENTS.md", "pytest.ini", ".gitignore"]:
        z.write(path)
with zipfile.ZipFile("StandFEM.zip") as z:
    assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
    print(len(z.namelist()), Path("StandFEM.zip").stat().st_size)

