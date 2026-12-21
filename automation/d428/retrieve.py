import subprocess as sp, time, json, concurrent.futures as cf, sys
from pathlib import Path

dest = Path(".femcache/artifacts")
dest.mkdir(exist_ok=True)


def fetch(task):
    rid, name = task
    try:
        r = sp.run(
            ["gh", "run", "download", rid, "-n", name, "-D", str(dest / name)],
            capture_output=True,
            timeout=480,
        )
    except sp.TimeoutExpired:
        print(name, "timed out")
        return
    if r.returncode == 0:
        (dest / name / "retrieved").touch()
        print(name, "ok", flush=True)
    else:
        print(name, r.stderr[:128], flush=True)


ids = list(sys.argv[1:])
while ids:
    missing = []
    incomplete = []
    for rid in ids:
        r = sp.run(
            [
                "gh",
                "api",
                "repos/MesiTaberu/fusion-calculix/actions/runs/"
                + rid
                + "/artifacts?per_page=100",
            ],
            capture_output=True,
        )
        if r.returncode:
            incomplete.append(rid)
            continue
        for item in json.loads(r.stdout)["artifacts"]:
            if not (dest / item["name"] / "retrieved").exists():
                missing.append((rid, item["name"]))
        if (
            sp.run(
                ["gh", "run", "view", rid, "--json", "status", "--jq", ".status"],
                capture_output=True,
            ).stdout.strip()
            != b"completed"
        ):
            incomplete.append(rid)
    if missing:
        with cf.ThreadPoolExecutor(3) as pool:
            list(pool.map(fetch, missing))
    if not incomplete:
        break
    ids = incomplete
    time.sleep(45)
