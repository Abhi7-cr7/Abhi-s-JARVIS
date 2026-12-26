"""JARVIS in its own window. Started by the desktop icon."""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "desktop.log"
PROFILE = Path.home() / ".jarvis-window"  # keeps the window apart from your normal browser


def port() -> int:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("PORT="):
                return int(line[5:].strip() or 8765)
    return 8765


def running(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/status", timeout=1) as r:
            return "missing" in json.load(r)
    except (OSError, ValueError):
        return False


def alert(message: str) -> None:
    if sys.platform == "darwin":
        script = 'on run argv\ndisplay alert "JARVIS" message (item 1 of argv)\nend run'
        subprocess.run(["osascript", "-e", script, message])
    elif sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, "JARVIS", 0)
    else:
        print(message)


def window_command(url: str):
    """Command that opens an app-style window and waits until it is closed."""
    args = [f"--app={url}", f"--user-data-dir={PROFILE}", "--window-size=1280,720",
            "--no-first-run", "--no-default-browser-check"]
    if sys.platform == "darwin":
        for name in ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"):
            for folder in (Path("/Applications"), Path.home() / "Applications"):
                if (folder / f"{name}.app").exists():
                    return ["open", "-n", "-W", "-a", str(folder / f"{name}.app"), "--args", *args]
    elif sys.platform == "win32":
        bases = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")]
        for tail in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
            for base in filter(None, bases):
                if (Path(base) / tail).exists():
                    return [str(Path(base) / tail), *args]
    else:
        for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            if shutil.which(name):
                return [shutil.which(name), *args]
    return None


def main() -> None:
    url = f"http://127.0.0.1:{port()}"
    server = None
    with LOG.open("w", encoding="utf-8") as log:
        try:
            if not running(url):
                server = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                     "--port", str(port()), "--log-level", "warning"],
                    cwd=ROOT, stdout=log, stderr=log,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                for _ in range(100):
                    if running(url) or server.poll() is not None:
                        break
                    time.sleep(0.2)
                if not running(url):
                    alert(f"JARVIS could not start. Details are in {LOG}")
                    return
            command = window_command(url)
            if command:
                subprocess.run(command)
            else:
                webbrowser.open(url)
                alert("Install Google Chrome for a separate window. Press OK to shut JARVIS down.")
        finally:
            if server and server.poll() is None:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    main()
