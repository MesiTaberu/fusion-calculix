"""Select local, standard Actions or ephemeral Colab CPU without exposing auth to jobs."""

from scripts.colab_guard import report, usage
import argparse, json, os, platform, re, shutil, subprocess, sys, tempfile, time, uuid, zipfile
from pathlib import Path

OPTIONS = {
    "backend": ("colab", "github", "local"),
    "variant": ("v03", "v02", "all"),
    "mesh": ("coarse", "medium", "fine"),
    "material": ("orthotropic", "isotropic", "both"),
    "connection": ("fixed", "joint", "both"),
    "study": (
        "standard",
        "material",
        "thickness",
        "convergence",
        "sensitivity",
        "full",
    ),
    "days": ("1", "3", "7"),
}


def changed(paths):
    hits = set()
    for p in paths:
        if p.startswith("variants/flat/"):
            hits.add("v02")
        elif p.startswith("variants/v03/"):
            hits.add("v03")
        elif p.startswith(("scripts/", "config/", "src/", "requirements.txt")):
            return "all"
    return next(iter(hits)) if len(hits) == 1 else "all"


def request():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--ci", action="store_true")
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--loadcases", default="all")
    for key, choices in OPTIONS.items():
        parser.add_argument("--" + key, choices=choices, default=choices[0])
    a = parser.parse_args()
    cfg = vars(a).copy()
    if a.ci or a.plan:
        if os.getenv("GITHUB_EVENT_NAME") == "push":
            if a.plan:
                before = os.getenv("BEFORE", "")
                paths = []
                if re.fullmatch("[0-9a-f]{40}", before) and before.strip("0"):
                    res = subprocess.run(
                        ["git", "diff", "--name-only", before, "HEAD"],
                        text=True,
                        capture_output=True,
                    )
                    if not res.returncode:
                        paths = res.stdout.splitlines()
                cfg.update(
                    backend="github", variant=changed(paths), loadcases="LC02,LC04"
                )
                Path(os.environ["RUNNER_TEMP"], "fem-plan.json").write_text(
                    json.dumps(cfg)
                )
            else:
                cfg = json.loads(
                    Path(os.environ["RUNNER_TEMP"], "fem-plan.json").read_text()
                )
        else:
            cfg.update(json.loads(os.environ["REQUEST"]))
    for key, options in OPTIONS.items():
        if cfg[key] not in options:
            raise ValueError(key)
    cases = cfg["loadcases"]
    if cases == "custom":
        cases = cfg.get("custom", "")
    cases = cases.replace(" ", "").upper()
    if cases != "ALL" and not re.fullmatch(
        r"LC(?:0[1-9]|1[01])(?:,LC(?:0[1-9]|1[01])){0,10}", cases
    ):
        raise ValueError("LC01 to LC11 only")
    cfg["loadcases"] = (
        "all" if cases == "ALL" else ",".join(dict.fromkeys(cases.split(",")))
    )
    cfg["ci"] = a.ci
    if a.plan:
        ident = "-".join(
            cfg[k]
            for k in ("variant", "material", "mesh", "connection", "loadcases", "study")
        ).replace(",", "_")
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            print(
                "id=" + ident,
                "backend=" + cfg["backend"],
                "days=" + cfg["days"],
                "manual="
                + ("yes" if os.environ["GITHUB_EVENT_NAME"] != "push" else "no"),
                "detail=" + ("yes" if cfg["detail"] else "no"),
                sep="\n",
                file=f,
            )
        return None
    return cfg


def package(dest, args):
    with zipfile.ZipFile(dest, "w", 8) as z:
        for pat in (
            "requirements.txt",
            "config/*.yaml",
            "variants/*/config/*.yaml",
            "variants/*/cad/*.step",
            "variants/*/cad/parts.json",
            "variants/*/summary.csv",
            "src/*.py",
            "scripts/*.py",
        ):
            for p in Path(".").glob(pat):
                if p.is_file() and not p.is_symlink():
                    z.write(p)
        z.writestr(
            "arguments.json", json.dumps([args, os.getenv("GITHUB_SHA", "local")])
        )


def colab(tmp, args, secret, ci, diagnostic=False):
    if not shutil.which("colab") or platform.system() not in ("Linux", "Darwin"):
        return "CLI unavailable on this host"
    env = os.environ.copy()
    if ci and not secret:
        return "COLAB_ADC_JSON is not configured"
    if secret:
        try:
            auth = json.loads(secret)
            if auth["type"] != "authorized_user" or not auth.get("refresh_token"):
                return "invalid ADC type"
            if set(auth) - set(
                "type client_id client_secret refresh_token quota_project_id universe_domain account".split()
            ):
                return "unsupported ADC fields"
            if auth.get("universe_domain", "googleapis.com") != "googleapis.com":
                return "unsupported ADC domain"
        except (KeyError, TypeError, ValueError):
            return "invalid ADC"
        key = tmp / "adc.json"
        key.write_text(secret)
        key.chmod(0o600)
        env["GOOGLE_APPLICATION_CREDENTIALS"] = str(key)
    name = "fem-" + uuid.uuid4().hex[:12]
    cli = ["colab", "--auth", "adc", "--config", str(tmp / "sessions.json")]

    def cmd(*parts, timeout=120):
        return subprocess.run(
            cli + list(parts),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=timeout,
            check=True,
            text=True,
        ).stdout

    gpu = diagnostic in ("gpu","d426")
    report("### Colab " + ("T4" if gpu else "CPU") + "\n\n|段階|有料残高 CU|消費 CU/h|稼働セッション数|\n|---|---:|---:|")
    stage = "ADC/usage"
    started = False
    try:
        balance, rate, active = usage(env, "開始前")
        initial = balance
        prepaid = env.get("COLAB_USE_PREPAID") == "true" and initial > 0
        blocks = [label for label, value in zip(
            ("有料CU残高あり", "CU消費中", "既存セッションあり"),
            (balance and not prepaid, rate, active),
        ) if value]
        if gpu and (not prepaid or balance < 2):
            return "GPU requires at least 2 prepaid CU"
        if blocks:
            reason = "起動見送り（" + "、".join(blocks) + "）"
            if diagnostic:
                report("\n" + reason)
                return None
            return reason
        if diagnostic is True:
            report("\n標準CPUの事前条件を満たしました。割当可否は未確認です。")
            return None
        if not diagnostic:
            package(tmp / "job.zip", args)
        stage = "CPU allocation"
        started = True
        cmd("new", "-s", name, *(["--gpu","T4"] if gpu else []), timeout=240)
        stage = "CPU usage check"
        for i in range(3):
            balance, rate, active = usage(env, f"起動後 {i+1}")
            if active > 1 or (not prepaid and (balance or rate)) or (rate and not balance):
                return "Unexpected CU or concurrent assignment"
            if active == 1 and (not gpu or rate>0):
                break
            time.sleep(3)
        else:
            return "CPU assignment not confirmed"
        if gpu:
            if rate<=0 or rate>5 or active!=1:
                return "GPU usage not confirmed or above 5 CU/h"
            stage = "GPU transfer"
            if diagnostic == "d426":
                cmd("upload","-s",name,"scripts/d426.py","content/d426.py")
                probe=tmp/"run426.py"
                probe.write_text("import sys,json\nsys.path.insert(0,'/content')\nfrom d426 import study\nprint('D425JSON'+json.dumps(study())+'END425')\n")
                stage="GPU solver"
            else:
                cmd("upload", "-s", name, "scripts/d425_gpu.py", "content/d425_gpu.py")
                cmd("upload", "-s", name, "D425-IP.npz", "content/D425-IP.npz")
                stage = "GPU verification"
                probe = tmp/"gpu.py"
                probe.write_text("import os,sys\nos.chdir('/content')\nsys.path.insert(0,'/content')\nfrom d425_gpu import benchmark\nimport json\nprint('D425JSON'+json.dumps(benchmark('D425-IP.npz'))+'END425')\n")
            output = cmd("exec","-s",name,"--timeout","150","-f",str(probe),timeout=180)
            match = re.search(r"D425JSON(\{[^\n]+\})END425",output)
            if not match:
                return "GPU result missing"
            data = json.loads(match.group(1))
            data['revision'] = os.environ.get('GITHUB_SHA')
            Path('gpu-result.json').write_text(json.dumps(data,indent=2))
            report("\n### D425 GPU\n\n```json\n"+json.dumps(data,indent=2)+"\n```")
            return None
        if diagnostic:
            stage = "CPU smoke"
            smoke = tmp / "smoke.py"
            smoke.write_text("assert sum(range(101)) == 5050\nprint('FEM_CPU_OK')\n")
            result = cmd("exec", "-s", name, "--timeout", "60", "-f", str(smoke))
            if "FEM_CPU_OK" not in result:
                return "CPU smoke failed"
            report("\nCPU演算成功。")
            return None
        stage = "transfer"
        cmd("upload", "-s", name, str(tmp / "job.zip"), "content/fem.zip")
        stage = "solve"
        response = cmd(
            "exec",
            "-s",
            name,
            "--timeout",
            "3600",
            "-f",
            "scripts/colab_job.py",
            timeout=3900,
        )
        for step in ("extract", "apt_update", "apt_install", "pip", "gmsh", "matrix", "archive"):
            if "FEM_ERROR_" + step in response:
                kind = re.search(r"FEM_KIND_(ModuleNotFound|Import|FileNotFound|Runtime|Type|Attribute|Key|Value|Permission|OS|Assertion)Error", response)
                frame = re.search(r"FEM_FRAME_(matrix|mesh|jobs|deck|solve|report|figures|gmsh|view|post|metrics|wood|connect)_(\d{1,6})", response)
                if frame:
                    report(f"\nDiagnostic location {frame[1]}.py L{frame[2]}")
                return "Colab failed at " + step + (" / " + kind[1] + "Error" if kind else "")
        stage = "retrieve"
        output = tmp / "report.zip"
        cmd("download", "-s", name, "content/report.zip", str(output), timeout=300)
        with zipfile.ZipFile(output) as z:
            if "report.md" not in z.namelist() or z.testzip():
                raise ValueError("incomplete report")
            z.extractall("out")
        return None
    except (subprocess.SubprocessError, OSError, ValueError, zipfile.BadZipFile):
        return "Colab failed at " + stage
    finally:
        if started:
            try:
                cmd("stop", "-s", name)
            except (OSError, subprocess.SubprocessError):
                report("\n⚠️ セッション停止を確認できません。Colabのセッション管理を確認してください。")
            else:
                try:
                    report("\n|段階|有料残高 CU|消費 CU/h|稼働セッション数|\n|---|---:|---:|---:|")
                    for i in range(4):
                        final, rate, active = usage(env, f"停止後 {i+1}")
                        if not rate and not active:
                            break
                        time.sleep(3)
                    if rate or active:
                        report("\n⚠️ 停止後も消費または稼働が残っています。")
                    report(f"\nアカウント残高差（開始前−停止後） {initial-final:.6f} CU。反映遅延の可能性あり。")
                except (subprocess.SubprocessError, OSError, ValueError):
                    report("\n停止後の使用状況は取得できませんでした。")


def main():
    if sys.argv[1:] in (["--gpu425"],["--gpu426"]):
        with tempfile.TemporaryDirectory() as tmp:
            error = colab(Path(tmp), [], os.environ.pop("COLAB_ADC_JSON", ""), True, "d426" if sys.argv[1]=="--gpu426" else "gpu")
        if error:
            report(error)
            raise SystemExit(1)
        return
    if sys.argv[1:] == ["--diagnose"]:
        with tempfile.TemporaryDirectory() as tmp:
            mode = "smoke" if os.getenv("CPU_SMOKE") == "true" else True
            error = colab(Path(tmp), [], os.environ.pop("COLAB_ADC_JSON", ""), True, mode)
        report("\n" + (error or "使用状況の診断完了。"))
        raise SystemExit(int(bool(error)))
    cfg = request()
    if not cfg:
        return
    secret = os.environ.pop("COLAB_ADC_JSON", "")
    args = []
    for key in ("variant", "mesh", "material", "connection", "loadcases", "study"):
        args.extend(["--" + key, cfg[key]])
    if cfg["detail"]:
        args.append("--detail")
    backend = cfg["backend"]
    start = time.monotonic()
    message = ""
    if backend == "colab":
        with tempfile.TemporaryDirectory() as tmp:
            message = colab(Path(tmp), args, secret, cfg["ci"])
        if message:
            print(message)
            backend = "github" if cfg["ci"] else "local"
    if backend == "github" and not cfg["ci"]:
        raise SystemExit("Select github in Run workflow, or run --backend local")
    if backend == "local" and cfg["ci"]:
        command = "python -m scripts.dispatch --backend local " + " ".join(args)
        print(command)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as f:
            print(
                "**未実行** ローカル環境で次を実行してください。\n\n`" + command + "`",
                file=f,
            )
        return
    if backend != "colab":
        subprocess.run(
            [sys.executable, "-m", "src.matrix", *args],
            check=True,
            timeout=9000,
            env=dict(os.environ, FEM_BACKEND=backend),
        )
    info = dict(
        requested=cfg["backend"],
        actual=backend,
        reason=message,
        elapsed_s=time.monotonic() - start,
    )
    Path("out/backend.json").write_text(json.dumps(info, indent=2))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            print(
                f"**実行先** {backend} ｜ 解析ジョブ {info['elapsed_s']:.1f} 秒  {message}\n",
                file=f,
            )


if __name__ == "__main__":
    main()
