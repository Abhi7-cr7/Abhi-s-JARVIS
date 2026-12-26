"""Put a JARVIS icon on your desktop: python install_desktop.py"""

import os
import plistlib
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def venv_python(name: str) -> Path:
    folder = "Scripts" if sys.platform == "win32" else "bin"
    path = ROOT / ".venv" / folder / name
    if not path.exists():
        sys.exit("Run setup_jarvis.py first.")
    return path


def mac(desktop: Path) -> Path:
    app = desktop / "JARVIS.app"
    binary = app / "Contents" / "MacOS" / "JARVIS"
    binary.parent.mkdir(parents=True, exist_ok=True)
    (app / "Contents" / "Resources").mkdir(exist_ok=True)
    command = shlex.join([str(venv_python("python")), str(ROOT / "desktop.py")])
    binary.write_text(f"#!/bin/sh\nexec {command}\n", encoding="utf-8")
    binary.chmod(0o755)
    shutil.copy(ROOT / "assets" / "jarvis.icns", app / "Contents" / "Resources")
    with (app / "Contents" / "Info.plist").open("wb") as f:
        plistlib.dump({
            "CFBundleName": "JARVIS",
            "CFBundleIdentifier": "local.jarvis.assistant",
            "CFBundleExecutable": "JARVIS",
            "CFBundleIconFile": "jarvis.icns",
            "CFBundlePackageType": "APPL",
            "NSMicrophoneUsageDescription": "JARVIS listens when you hold the talk button.",
        }, f)
    return app


def windows() -> None:
    # Ask Windows for the real Desktop folder (it may be inside OneDrive).
    script = (
        "$s=(New-Object -ComObject WScript.Shell);"
        "$l=$s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'JARVIS.lnk'));"
        "$l.TargetPath=$env:J_PY;$l.Arguments='\"'+$env:J_SCRIPT+'\"';"
        "$l.WorkingDirectory=$env:J_ROOT;$l.IconLocation=$env:J_ICON;$l.Save()"
    )
    env = os.environ | {
        "J_PY": str(venv_python("pythonw.exe")), "J_SCRIPT": str(ROOT / "desktop.py"),
        "J_ROOT": str(ROOT), "J_ICON": str(ROOT / "assets" / "jarvis.ico"),
    }
    subprocess.check_call(["powershell", "-NoProfile", "-Command", script], env=env)


def linux(desktop: Path) -> None:
    entry = desktop / "jarvis.desktop"
    entry.write_text(
        "[Desktop Entry]\nType=Application\nName=JARVIS\n"
        f'Exec="{venv_python("python")}" "{ROOT / "desktop.py"}"\n'
        f"Icon={ROOT / 'assets' / 'jarvis.png'}\nTerminal=false\n",
        encoding="utf-8",
    )
    entry.chmod(0o755)


if __name__ == "__main__":
    if sys.platform == "win32":
        windows()
    else:
        desktop = Path.home() / "Desktop"
        desktop.mkdir(exist_ok=True)
        mac(desktop) if sys.platform == "darwin" else linux(desktop)
    print("Done. Double-click JARVIS on your desktop.")
