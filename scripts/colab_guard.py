import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def report(line):
    print(line, flush=True)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as f:
            print(line, file=f)


def metrics(raw):
    values = json.loads(raw)
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError("usage schema")
    balance, rate, active = values
    for n in (balance, rate):
        if type(n) not in (float, int) or not 0 <= n <= 1e12:
            raise ValueError("invalid CU")
    if type(active) is not int or not 0 <= active <= 100000:
        raise ValueError("invalid count")
    return balance, rate, active


def usage(env, phase):
    python = Path(shutil.which("colab")).resolve().with_name("python")
    raw = subprocess.run(
        [str(python) if python.exists() else sys.executable, "scripts/colab_usage.py"],
        env=env, capture_output=True, text=True, check=True, timeout=90,
        stdin=subprocess.DEVNULL,
    ).stdout
    balance, rate, active = metrics(raw)
    report(f"| {phase} | {balance} | {rate} | {active} |")
    return balance, rate, active
