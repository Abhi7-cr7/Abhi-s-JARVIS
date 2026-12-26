"""Guided key entry. Input is hidden and saved only to .env on this computer."""

import os
from getpass import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"

STEPS = [
    ("GROQ_API_KEY", "Groq API key", "Create one at https://console.groq.com/keys", True),
    ("FISH_API_KEY", "Fish Audio API key", "Create one in the API section of https://fish.audio", True),
    ("FISH_VOICE_ID", "Fish Audio voice model ID",
     "Open the voice on fish.audio; the ID is the long code in the page address", False),
]


def main() -> None:
    source = ENV if ENV.exists() else ROOT / ".env.example"
    lines = source.read_text(encoding="utf-8").splitlines()
    current = dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))

    for number, (name, label, help_text, secret) in enumerate(STEPS, 1):
        print(f"\nStep {number} of {len(STEPS)}: {label}\n  {help_text}")
        if current.get(name):
            print("  Already set. Press Enter to keep it.")
        value = (getpass if secret else input)("  Paste here: ").strip().strip("\"'")
        if value:
            current[name] = value

    out = []
    for line in lines:
        key = line.split("=", 1)[0]
        out.append(f"{key}={current[key]}" if "=" in line and key in current else line)
    ENV.write_text("\n".join(out) + "\n", encoding="utf-8")
    if os.name == "posix":
        ENV.chmod(0o600)

    empty = [label for name, label, _, _ in STEPS if not current.get(name)]
    print(f"\nStill missing: {', '.join(empty)}" if empty else "\nAll set. Next: python run.py")


if __name__ == "__main__":
    main()
