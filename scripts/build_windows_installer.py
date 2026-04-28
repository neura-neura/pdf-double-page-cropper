from __future__ import annotations

import subprocess
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = ROOT / "dist"
INSTALLER_NAME = "PDFDoublePageCropperSetup"
ISS_FILE = ROOT / "scripts" / "pdf_double_page_cropper_installer.iss"


def ensure_inno_setup() -> Path:
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "Inno Setup 6 was not found. Install it first with winget or adjust the candidate paths in scripts/build_windows_installer.py."
    )


def build_executable() -> Path:
    command = [sys.executable, str(ROOT / "scripts" / "build_windows_exe.py")]
    subprocess.run(command, cwd=ROOT, check=True)
    return DIST_DIR / "PDFDoublePageCropper.exe"


def build_installer(executable_path: Path) -> Path:
    compiler = ensure_inno_setup()
    command = [
        str(compiler),
        f"/DAppExecutable={executable_path}",
        f"/DAppRoot={ROOT}",
        f"/DInstallerOutputDir={DIST_DIR}",
        f"/DInstallerBaseName={INSTALLER_NAME}",
        str(ISS_FILE),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return DIST_DIR / f"{INSTALLER_NAME}.exe"


def main() -> int:
    executable_path = build_executable()
    installer_path = build_installer(executable_path)
    print(f"Windows executable: {executable_path}")
    print(f"Windows installer: {installer_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
