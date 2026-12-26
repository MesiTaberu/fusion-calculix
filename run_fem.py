"""Submit a pre-approved study using the signed-in user's GitHub CLI."""

import argparse
import json
import shutil
import subprocess

HUB = "MesiTaberu/furniture-fem"
TARGETS = {
    "desk": (
        "desk",
        "backend variant mesh material connection loadcases study detail days",
    ),
    "joints": ("joints", "backend model days"),
    "check": ("colab-check", "mode"),
}


def main():
    parser = argparse.ArgumentParser(
        description="非公開の共通 Actions で実行。認証はローカルの gh を使用します。"
    )
    parser.add_argument(
        "target", choices=TARGETS, nargs="?", default=next(iter(TARGETS))
    )
    parser.add_argument(
        "fields",
        metavar="key=value",
        nargs="*",
        help="Actions の入力。例 backend=github",
    )
    parser.add_argument("--web", action="store_true", help="手動実行の画面を開く")
    parser.add_argument(
        "--dry-run", action="store_true", help="実行せず送信先と条件を表示"
    )
    args = parser.parse_args()
    workflow, keys = TARGETS[args.target]
    options = {}
    for item in args.fields:
        key, sep, value = item.partition("=")
        if (
            not sep
            or key not in keys.split()
            or key in options
            or len(value) > 100
            or not value.isascii()
            or not value.isprintable()
        ):
            parser.error("指定可能な入力は " + keys)
        options[key] = value
    url = f"https://github.com/{HUB}/actions/workflows/{workflow}.yml"
    print(url, flush=True)
    if args.dry_run:
        print(json.dumps(options))
        return
    if args.web:
        if options:
            parser.error("--web のときは開いた画面で条件を選びます")
        import webbrowser

        webbrowser.open(url)
        return
    if not shutil.which("gh"):
        parser.error("GitHub CLI を導入して gh auth login を実行してください")
    info = json.loads(
        subprocess.check_output(
            ["gh", "api", "--hostname", "github.com", "repos/" + HUB]
        )
    )
    if (
        info.get("full_name") != HUB
        or info.get("visibility") != "private"
        or info.get("default_branch") != "main"
    ):
        parser.error("非公開の送信先を確認できません")
    cmd = [
        "gh",
        "workflow",
        "run",
        workflow + ".yml",
        "--repo",
        "github.com/" + HUB,
        "--ref",
        "main",
    ]
    if not options:
        options = (
            {"mode": "registration"} if args.target == "check" else {"backend": "colab"}
        )
    for key, value in options.items():
        cmd += ["-f", key + "=" + value]
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
