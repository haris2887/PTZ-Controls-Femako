# Femako PTZ Controller — Touch Portal Plugin

> Native Touch Portal plugin for VISCA over IP PTZ camera control.  
> Pan, Tilt, Zoom, Focus and Preset recall — no scripts, no hotkeys, no OBS dependency.

[![Release](https://img.shields.io/github/v/release/haris2887/PTZ-Controls-Femako?color=e63030&style=flat-square)](https://github.com/haris2887/PTZ-Controls-Femako/releases/latest)
[![Python](https://img.shields.io/badge/python-3.11-e63030?style=flat-square)](https://www.python.org/downloads/release/python-3119/)
[![Touch Portal](https://img.shields.io/badge/Touch%20Portal-v3.0%2B-e63030?style=flat-square)](https://www.touch-portal.com/)
[![License](https://img.shields.io/github/license/haris2887/PTZ-Controls-Femako?color=e63030&style=flat-square)](LICENSE)

---

## 🌐 Landing Page

**[→ haris2887.github.io/PTZ-Controls-Femako](https://haris2887.github.io/PTZ-Controls-Femako)**

---

## ⬇️ Download

**[Download femako-ptz-plugin.tpp (latest release)](https://github.com/haris2887/PTZ-Controls-Femako/releases/latest/download/femako-ptz-plugin.tpp)**

---

## Features

- **Pan Left / Right** — tap for burst, hold for continuous
- **Tilt Up / Down** — tap for burst, hold for continuous
- **Zoom In / Out** — tap for burst, hold for continuous
- **Focus Near / Far** — manual focus with speed 1–7, hold support
- **Auto Focus Toggle** — switch between auto and manual focus mode
- **Stop Movement** — immediately halts all movement
- **Recall Preset 1–5** — move camera to saved position
- **Save Preset 1–5** — save current position

All 12 actions are **draggable** in Touch Portal's UI.  
All movement actions support **hold functionality** — camera moves while held, stops on release.

---

## Requirements

| Requirement | Version |
|---|---|
| Python | **3.11.x** (see note below) |
| Touch Portal | v3.0 or higher |
| touchportal-api | 1.7.10 |
| pyee | >= 8.0, < 12.0 |
| Camera Protocol | VISCA over IP (TCP) |
| OS | Windows 10/11, macOS Monterey+ |

> ⚠️ **Python version matters.** This plugin requires Python **3.11 specifically**.  
> Python 3.12, 3.13, and 3.14 will fail due to a `pyee` dependency conflict with the Touch Portal API library.

---

## Installation

### Step 1 — Install Python 3.11

Download from [python.org/downloads/release/python-3119](https://www.python.org/downloads/release/python-3119/)

During the Windows install, tick:
- ✅ **Add Python 3.11 to PATH**
- ✅ **Install for all users**

### Step 2 — Install Python Dependencies

**Windows (single Python install):**
```
pip install touchportal-api "pyee>=8,<12"
```

**Windows (multiple Python versions installed):**
```
py -3.11 -m pip install touchportal-api "pyee>=8,<12"
```

**macOS:**
```
python3.11 -m pip install touchportal-api "pyee>=8,<12"
```

Verify the install:
```
py -3.11 -c "import TouchPortalAPI; print('OK')"
```
You should see: `OK`

> **Note:** The package installs as lowercase `touchportal-api` but imports in Python as `TouchPortalAPI` — this is normal.

### Step 3 — Import the Plugin into Touch Portal

1. [Download the latest .tpp release](https://github.com/haris2887/PTZ-Controls-Femako/releases/latest/download/femako-ptz-plugin.tpp)
2. Open Touch Portal → **Settings → Plug-ins → Import Plug-in**
3. Select `femako-ptz-plugin.tpp`
4. Restart Touch Portal when prompted

### Step 4 — Configure Camera Settings

In Touch Portal → **Settings → Plug-ins → Femako PTZ Controller**:

| Setting | Value |
|---|---|
| Camera IP | Your camera's local IP address |
| Camera Port | `1259` (Femako VISCA default) |
| Pan/Tilt Speed | `12` (range 1–24) |
| Zoom Speed | `5` (range 1–7) |

---

## Available States (for button feedback)

| State | Description |
|---|---|
| Camera Connection Status | `Connected` / `Disconnected` / `Timeout` |
| Last PTZ Action | e.g. `Recall Preset 2`, `Pan Left` |

---

## Troubleshooting

**Plugin won't start:**
- Run `py -3.11 femako_ptz.py` from the plugin folder and check output
- Verify with: `py -3.11 -c "import TouchPortalAPI; print('OK')"`
- Check `femako_ptz.log` in the plugin folder for detailed errors

**Camera not responding:**
- Verify the Camera IP in plugin settings is correct
- Test connectivity: `ping <camera-ip>`
- Confirm VISCA port 1259 is correct for your camera model

**Connection Status shows Disconnected:**
- Camera may be on a different VLAN — ensure the PC running Touch Portal has network access to the camera

**Actions not draggable in Touch Portal UI:**
- Remove and re-import the plugin — old versions lacked the `tryInline` flag

---

## Repo Structure

```
PTZ-Controls-Femako/
├── index.html                    # GitHub Pages landing page
├── README.md                     # This file
├── LICENSE
├── femako-ptz-plugin/
│   ├── femako_ptz.py             # Main plugin (Python)
│   ├── entry.tp                  # Touch Portal plugin descriptor
│   ├── start.bat                 # Windows launcher (py -3.11)
│   ├── start.sh                  # macOS launcher
│   └── requirements.txt          # Python dependencies
└── docs/
    └── TROUBLESHOOTING.md
```

---

## Changelog

### v1.4
- Added Focus Near, Focus Far, and Auto Focus actions
- Focus speed range 1–7 (matching camera's native VISCA capability)

### v1.3
- Fixed crash on rapid button tapping
- Replaced per-tap thread spawning with single persistent command queue worker
- Added 80ms debounce to drop duplicate rapid commands
- Persistent camera socket with auto-reconnect instead of open/close per command

### v1.2
- Fixed `@TP.on()` module-level decorator error — decorators now correctly registered on client instance
- Fixed `onDisconnect` → `onShutdown` (correct TYPES enum value for touchportal-api 1.7.10)

### v1.1
- Fixed pip package name (`touchportal-api` lowercase)
- Pinned `pyee < 12` to fix `ExecutorEventEmitter` import error on Python 3.14
- `start.bat` now explicitly targets `py -3.11`

### v1.0
- Initial release

---

## License

MIT — free to use, modify, and distribute.

---

## Contributing

Issues and PRs welcome. If your camera needs different VISCA command bytes, open an issue with your camera model and protocol trace output.
