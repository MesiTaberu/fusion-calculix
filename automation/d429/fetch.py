"""Fetch only small D429 result sets via authenticated gh."""

from pathlib import Path
import concurrent.futures as cf, subprocess as sp, sys, json, time, re

dest = Path(".femcache/data429")


def get(pair):
    rid, name = pair
    if not re.fullmatch("[A-Za-z0-9-]+", name):
        raise ValueError(name)
    folder = dest / name
    if (folder / "comparison.csv").is_file() and (folder / "ok").exists():
        return
    try:
        with __import__("tempfile").TemporaryDirectory(dir=dest.parent) as tmp:
            sp.run(
                ["gh", "run", "download", rid, "-n", name, "-D", tmp],
                check=True,
                timeout=150,
            )
            __import__("shutil").copytree(tmp, folder, dirs_exist_ok=True)
            (folder / "ok").touch()
            print(name, flush=True)
    except (sp.SubprocessError, OSError):
        print("retry", name, flush=True)


if __name__ == "__main__":
    ids = sys.argv[1:]
    dest.mkdir(exist_ok=True, parents=True)
    while ids:
        pairs = []
        pending = []
        for rid in ids:
            try:
                r = json.loads(
                    sp.check_output(
                        ["gh", "run", "view", rid, "--json", "status,conclusion"]
                    )
                )
                meta = json.loads(
                    sp.check_output(
                        [
                            "gh",
                            "api",
                            "repos/MesiTaberu/fusion-calculix/actions/runs/"
                            + rid
                            + "/artifacts?per_page=100",
                        ]
                    )
                )
                pairs.extend((rid, m["name"]) for m in meta["artifacts"])
                if r["status"] != "completed":
                    pending.append(rid)
                elif r["conclusion"] != "success":
                    print("check", rid, r, flush=True)
            except sp.CalledProcessError:
                pending.append(rid)
        with cf.ThreadPoolExecutor(4) as ex:
            list(ex.map(get, pairs))
        ids = list(
            set(pending + [rid for rid, n in pairs if not (dest / n / "ok").exists()])
        )
        if ids:
            time.sleep(45)
