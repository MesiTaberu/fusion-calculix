"""External worker launched by the Fusion Analysis menu."""

from pathlib import Path
import subprocess, sys, shutil
from .dispatch import package


def main(mode, args):
    if mode == "export":
        dest = Path("fem.zip")
        package(dest, args)
    elif mode == "matrix":
        subprocess.run([sys.executable, "-u", "-m", "src.matrix", *args], check=True)
        folder = Path("out/fusion")
        if not list(folder.rglob("*.surface.json")):
            raise RuntimeError("No Fusion surfaces")
        dest = shutil.make_archive("out/fusion", "zip", folder)
    else:
        raise ValueError(mode)
    print(Path(dest).resolve())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
