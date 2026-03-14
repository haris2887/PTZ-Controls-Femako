# Troubleshooting Guide — Femako PTZ Controller

---

## Plugin Won't Start

### Error: `ModuleNotFoundError: No module named 'TouchPortalAPI'`

Python dependencies not installed, or installed into the wrong Python version.

**Fix:**
```
py -3.11 -m pip install touchportal-api "pyee>=8,<12"
```

Verify:
```
py -3.11 -c "import TouchPortalAPI; print('OK')"
```

---

### Error: `ImportError: cannot import name 'ExecutorEventEmitter' from 'pyee'`

pyee version is too new (v13+). Must be pinned below v12.

**Fix:**
```
py -3.11 -m pip install "pyee>=8,<12" --force-reinstall
```

---

### Error: `AttributeError: module 'TouchPortalAPI' has no attribute 'on'`

Running on Python 3.14 instead of 3.11.

**Fix:** Always use `py -3.11` explicitly:
```
py -3.11 femako_ptz.py
```

Or use the provided `start.bat` which handles this automatically.

---

### Error: `AttributeError: type object 'TYPES' has no attribute 'onDisconnect'`

Old version of the plugin. Update to v1.2 or later.

---

## Camera Not Responding

### Connection Status shows `Disconnected` or `Timeout`

1. Verify the Camera IP in Touch Portal → Settings → Plug-ins → Femako PTZ Controller
2. Test basic connectivity:
   ```
   ping 192.168.x.x
   ```
3. Confirm the camera is powered on and connected to the same network
4. Confirm VISCA port — default for Femako cameras is **1259**. Check your camera's web interface under Network → Port Settings

---

### Camera on Different VLAN

If your camera is on a separate VLAN (e.g. a dedicated CCTV VLAN), the PC running Touch Portal must have a routed path to the camera's IP.

Check your firewall/router allows TCP traffic from the PC's subnet to the camera's subnet on port 1259.

---

## Actions Not Draggable in Touch Portal

Old versions of this plugin (pre v1.2) were missing the `tryInline: true` flag in `entry.tp`.

**Fix:**
1. In Touch Portal → Settings → Plug-ins → remove the Femako PTZ plugin
2. Re-import the latest `.tpp` file
3. Restart Touch Portal

---

## Rapid Tapping Crashes the Plugin

Old versions (pre v1.3) spawned a new thread per button tap, causing socket exhaustion on rapid input.

**Fix:** Update to v1.3 or later. The new version uses a single command queue worker and persistent socket.

---

## Plugin Crashes When RDP Disconnects

This is a Windows behaviour — hotkeys and global keyboard hooks stop working when an RDP session is put into headless state.

**Workaround:** Instead of closing RDP, use `CTRL + ALT + HOME` to return to your local desktop while leaving the RDP session active in the background.

Alternatively, use VNC (TightVNC/RealVNC) instead of RDP — VNC does not lock the session on disconnect.

---

## Checking the Plugin Log

The plugin writes detailed logs to:
```
%APPDATA%\TouchPortal\plugins\femako-ptz-plugin\femako_ptz.log
```

Open this file to see connection attempts, VISCA commands sent, and any errors.

---

## Getting Help

Open an issue on GitHub: [github.com/haris2887/PTZ-Controls-Femako/issues](https://github.com/haris2887/PTZ-Controls-Femako/issues)

Include:
- Your OS and Python version (`py -3.11 --version`)
- Touch Portal version
- Camera model
- Contents of `femako_ptz.log`
