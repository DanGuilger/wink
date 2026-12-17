"""Make the Windows installer from dist/Wink. Run with `pnpm installer`."""

import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPILER = "Inno Setup 6/ISCC.exe"
PLACES = ("LOCALAPPDATA", "ProgramFiles(x86)", "ProgramFiles")


def compiler() -> str:
    """Inno Setup, wherever it was installed."""
    roots = [Path(os.environ[name]) for name in PLACES if name in os.environ]
    for path in (
        path for root in roots for path in (root / COMPILER, root / "Programs" / COMPILER)
    ):
        if path.is_file():
            return str(path)
    found = shutil.which("ISCC")
    return found or sys.exit(
        "The installer needs Inno Setup 6.7 or newer: winget install JRSoftware.InnoSetup"
    )


def main() -> None:
    project = tomllib.loads((HERE.parent / "pyproject.toml").read_text(encoding="utf-8"))
    version = project["project"]["version"]
    subprocess.run(
        [compiler(), "/Qp", f"/DVersion={version}", str(HERE / "wink.iss")], check=True
    )


if __name__ == "__main__":
    main()
