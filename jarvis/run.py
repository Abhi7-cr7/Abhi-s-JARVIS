"""Start JARVIS: python run.py"""

import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")

# Re-launch inside the virtual environment if needed.
if VENV.exists() and Path(sys.prefix) != ROOT / ".venv":
    sys.exit(subprocess.call([str(VENV), str(Path(__file__).resolve())]))

try:
    import uvicorn

    from app import config
except ImportError:
    sys.exit("Not installed yet. Run: python setup_jarvis.py")

port = int(config.get("PORT", "8765"))
url = f"http://127.0.0.1:{port}"
if config.missing():
    print("Missing:", ", ".join(config.missing()), "(run: python setup_keys.py)")
print("JARVIS is at", url)
threading.Timer(1.5, webbrowser.open, [url]).start()
uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="warning")
