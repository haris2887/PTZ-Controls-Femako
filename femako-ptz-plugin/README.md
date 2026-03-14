# Femako PTZ Controller — Touch Portal Plugin v1.1

Native Touch Portal plugin for VISCA over IP PTZ camera control.
No external scripts — runs entirely inside Touch Portal.

---

## Requirements

- Python 3.11.x (specifically — NOT 3.14)
- Touch Portal v3.0 or higher
- touchportal-api 1.7.10
- pyee >= 8.0, < 12.0

---

## Install Dependencies (Windows — with multiple Python versions)

Because you have both Python 3.11 and 3.14 installed, always use
the `py -3.11` launcher to ensure the right version is used.

Open Command Prompt and run:

```
py -3.11 -m pip install touchportal-api "pyee>=8,<12"
```

Verify the install:

```
py -3.11 -c "import TouchPortalAPI; print('OK')"
```

You should see: OK

---

## Install Dependencies (macOS)

```
python3.11 -m pip install touchportal-api "pyee>=8,<12"
```

Verify:

```
python3.11 -c "import TouchPortalAPI; print('OK')"
```

---

## Install the Plugin into Touch Portal

Option A — Import .tpp (easiest):
1. In Touch Portal: Settings → Plug-ins → Import Plug-in
2. Select femako-ptz-plugin.tpp
3. Restart Touch Portal when prompted

Option B — Manual copy:
- Windows: copy femako-ptz-plugin folder to %APPDATA%\TouchPortal\plugins\
- macOS:   copy femako-ptz-plugin folder to ~/Documents/TouchPortal/plugins/
- Restart Touch Portal

---

## Configure Camera Settings

In Touch Portal → Settings → Plug-ins → Femako PTZ Controller:

  Camera IP      : Your camera's local IP address
  Camera Port    : 1259  (Femako VISCA default)
  Pan/Tilt Speed : 1-24  (default 12)
  Zoom Speed     : 1-7   (default 5)

---

## Available Actions (under Femako PTZ category)

  Pan Left        Tap = 600ms burst, Hold = continuous until released
  Pan Right       Tap = 600ms burst, Hold = continuous until released
  Tilt Up         Tap = 600ms burst, Hold = continuous until released
  Tilt Down       Tap = 600ms burst, Hold = continuous until released
  Zoom In         Tap = 600ms burst, Hold = continuous until released
  Zoom Out        Tap = 600ms burst, Hold = continuous until released
  Stop Movement   Immediately stops all movement
  Recall Preset   Move to preset position 1-5 (dropdown)
  Save Preset     Save current position as preset 1-5 (dropdown)

---

## Available States (for button feedback in Touch Portal)

  Camera Connection Status   "Connected" / "Disconnected" / "Timeout"
  Last PTZ Action            e.g. "Recall Preset 2", "Pan Left"

---

## Troubleshooting

Plugin won't start:
  - Open femako_ptz.log in the plugin folder for detailed errors
  - Make sure py -3.11 -m pip install was used, not plain pip install
  - Verify with: py -3.11 -c "import TouchPortalAPI; print('OK')"

Camera not responding:
  - Verify camera IP in plugin settings
  - Test connectivity: ping <camera-ip>
  - Confirm VISCA port 1259 is correct for your camera model

Connection Status shows Disconnected:
  - Camera may be on a different VLAN — ensure routing between
    the PC running Touch Portal and the camera is in place

---

## Changelog

v1.1
  - Fixed pyee compatibility (pinned pyee < 12)
  - Fixed pip package name (touchportal-api lowercase)
  - start.bat now explicitly targets py -3.11
  - Improved settings parser for all TP settings formats
  - Added console logging output for TP plugin log viewer
  - Cleaner error handling and connection state reporting

v1.0
  - Initial release
