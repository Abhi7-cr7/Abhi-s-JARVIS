"""One-command install: python setup_jarvis.py"""

import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if sys.version_info < (3, 10):
    sys.exit("JARVIS needs Python 3.10 or newer.")
venv.create(ROOT / ".venv", with_pip=True)
python = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
subprocess.check_call([str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
if not (ROOT / ".env").exists():
    shutil.copy(ROOT / ".env.example", ROOT / ".env")
print("\nInstalled. Next: python setup_keys.py")
