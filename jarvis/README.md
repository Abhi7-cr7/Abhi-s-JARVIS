# JARVIS

A voice assistant that uses your interface photo, Groq (speech-to-text and chat) and Fish Audio (voice).

## Setup
Needs Python 3.10+ and a recent Chrome, Edge, Firefox or Safari. On Windows use `py` if `python` is not found; on macOS/Linux use `python3`.

1. Install: `python setup_jarvis.py`
2. Enter keys: `python setup_keys.py` (typing is hidden; keys are saved to `.env`)
3. Run: `python run.py`, then click **Click to wake JARVIS**

## Keys
- **Groq API key:** https://console.groq.com/keys
- **Fish Audio API key:** the API section of https://fish.audio
- **Fish voice model ID:** open the voice on fish.audio and copy the code at the end of the address

Keep `.env` private. Do not share or commit it.

## Use
Hold **Space** or the microphone in the picture to talk. Or type. **Esc** stops JARVIS; talking or typing interrupts it too.

## Customising
- **Overlay positions:** `static/layout.js` (percentages of the photo)
- **Another photo:** replace `static/interface.png`, then adjust `layout.js`, plus `#mic`, `#form` and `#transcript` in `style.css`
- **Personality:** `app/personality.py`
- **Voice, models, how you are addressed:** `.env` (restart after editing)

## Note
The clock, CPU/RAM figures and status text are part of your photo, so they do not change.

## Problems
| Message | Fix |
|---|---|
| Rejected the API key | Run `setup_keys.py` again, then restart |
| Out of credit | Check your account balance with that provider |
| Refused the request | Check the voice ID and model names in `.env` |
| Port already in use | Change `PORT` in `.env` |

## Desktop icon
Run `python install_desktop.py`, then double-click **JARVIS** on the desktop. Needs Chrome or Edge. Quit with Cmd+Q on Mac, or close the window on Windows. If you move this folder, run `setup_jarvis.py` and `install_desktop.py` again.
