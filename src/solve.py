import subprocess, os, sys, time, hashlib, psutil, shutil, json
from pathlib import Path


def run(root, job="main"):
    root = Path(root).resolve()
    ccx = Path(__file__).resolve().parents[1] / "tools/ccx/Library/bin/ccx.exe"
    exe = str(ccx) if ccx.exists() else shutil.which("ccx")
    if not exe:
        raise RuntimeError("Install ccx")
    sig = hashlib.sha256(
        Path(exe).read_bytes()
        + b"".join(f.read_bytes() for f in sorted(root.glob("*.inp")))
    ).hexdigest()
    done = root / "done.json"
    outputs = [root / (job + s) for s in [".frd", ".dat", ".sta"]]
    if (
        done.exists()
        and json.loads(done.read_text())["sha"] == sig
        and all(p.exists() and p.stat().st_size for p in outputs)
    ):
        return
    done.unlink(missing_ok=True)
    mem = psutil.virtual_memory().available
    cpu = os.cpu_count() or 1
    threads = str(max(1, min(cpu // 2, 4, mem // 2**30)))
    start = time.monotonic()
    peak = 0
    log = root / "solver.log"
    with log.open("w") as f:
        proc = subprocess.Popen(
            [exe, job],
            cwd=root,
            stdout=f,
            stderr=subprocess.STDOUT,
            env=dict(
                os.environ,
                OMP_NUM_THREADS=threads,
                OPENBLAS_NUM_THREADS="1",
                CCX_NPROC_RESULTS=threads,
            ),
        )
        while proc.poll() is None:
            if time.monotonic() - start > int(os.getenv("CCX_TIMEOUT", "900")):
                proc.kill()
                proc.wait()
                raise TimeoutError(job)
            try:
                peak = max(peak, psutil.Process(proc.pid).memory_info().rss)
            except psutil.Error:
                pass
            time.sleep(0.05)
    s = log.read_text(errors="replace")
    if (
        proc.returncode
        or "Job finished" not in s
        or "*ERROR" in s
        or "singular" in s.lower()
    ):
        raise RuntimeError(s[-1200:])
    info = dict(
        sha=sig,
        seconds=time.monotonic() - start,
        peakRSS=peak,
        available=mem,
        cpu=cpu,
        threads=threads,
    )
    done.write_text(json.dumps(info, indent=2))
    print(info)


if __name__ == "__main__":
    run(sys.argv[1])
