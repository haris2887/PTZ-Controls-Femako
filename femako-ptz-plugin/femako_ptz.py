#!/usr/bin/env python3
"""
Femako PTZ Controller - Touch Portal Plugin v1.3
Controls VISCA over IP PTZ cameras from Touch Portal
Supports: Pan, Tilt, Zoom, Preset Save/Recall

Key fix in v1.3:
  - Replaced per-tap thread spawning with a single persistent command queue worker
  - Rapid button tapping no longer crashes the plugin or drops the TP connection
  - Added debounce: duplicate commands within 80ms are dropped
  - Persistent camera socket with auto-reconnect instead of open/close per command

Compatible: Windows & macOS | Python 3.11 | pyee<12 | touchportal-api 1.7.10
"""

import sys
import queue
import socket
import threading
import time
import logging

# ─── Compatibility check ──────────────────────────────────────────────────────
if sys.version_info < (3, 8):
    print("ERROR: Python 3.8 or higher required. You are running:", sys.version)
    sys.exit(1)

import TouchPortalAPI as TP

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    filename="femako_ptz.log",
    filemode="a",
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.DEBUG
)
log = logging.getLogger(__name__)
console = logging.StreamHandler(sys.stdout)
console.setLevel(logging.INFO)
console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
log.addHandler(console)

log.info("Femako PTZ Controller v1.4 starting (Python %s)", sys.version.split()[0])

# ─── Plugin ID ────────────────────────────────────────────────────────────────
PLUGIN_ID = "com.haris.femako.ptz"

# ─── Create client FIRST — all decorators register on this instance ───────────
client = TP.Client(PLUGIN_ID)

# ─── Default Settings ─────────────────────────────────────────────────────────
camera_ip   = "192.168.1.100"
camera_port = 1259
pan_speed   = 12
zoom_speed  = 5

# ─── VISCA Command Builders ───────────────────────────────────────────────────

def vc(*b):
    return bytearray(b)

VISCA_STOP      = vc(0x81, 0x01, 0x06, 0x01, 0x0C, 0x0C, 0x03, 0x03, 0xFF)
VISCA_ZOOM_STOP = vc(0x81, 0x01, 0x04, 0x07, 0x00, 0xFF)

def cmd_pan_left(speed):
    s = max(1, min(24, int(speed)))
    return vc(0x81, 0x01, 0x06, 0x01, s, 0x0C, 0x01, 0x03, 0xFF)

def cmd_pan_right(speed):
    s = max(1, min(24, int(speed)))
    return vc(0x81, 0x01, 0x06, 0x01, s, 0x0C, 0x02, 0x03, 0xFF)

def cmd_tilt_up(speed):
    s = max(1, min(20, int(speed)))
    return vc(0x81, 0x01, 0x06, 0x01, 0x0C, s, 0x03, 0x01, 0xFF)

def cmd_tilt_down(speed):
    s = max(1, min(20, int(speed)))
    return vc(0x81, 0x01, 0x06, 0x01, 0x0C, s, 0x03, 0x02, 0xFF)

def cmd_zoom_in(speed):
    s = max(0, min(7, int(speed)))
    return vc(0x81, 0x01, 0x04, 0x07, 0x20 | s, 0xFF)

def cmd_zoom_out(speed):
    s = max(0, min(7, int(speed)))
    return vc(0x81, 0x01, 0x04, 0x07, 0x30 | s, 0xFF)

def cmd_focus_near(speed):
    s = max(0, min(7, int(speed)))
    return vc(0x81, 0x01, 0x04, 0x08, 0x30 | s, 0xFF)

def cmd_focus_far(speed):
    s = max(0, min(7, int(speed)))
    return vc(0x81, 0x01, 0x04, 0x08, 0x20 | s, 0xFF)

VISCA_FOCUS_STOP    = vc(0x81, 0x01, 0x04, 0x08, 0x00, 0xFF)
VISCA_FOCUS_AUTO    = vc(0x81, 0x01, 0x04, 0x38, 0x02, 0xFF)  # Auto focus ON
VISCA_FOCUS_MANUAL  = vc(0x81, 0x01, 0x04, 0x38, 0x03, 0xFF)  # Auto focus OFF (manual)

def cmd_preset_recall(number):
    n = max(0, min(4, int(number) - 1))
    return vc(0x81, 0x01, 0x04, 0x3F, 0x02, n, 0xFF)

def cmd_preset_save(number):
    n = max(0, min(4, int(number) - 1))
    return vc(0x81, 0x01, 0x04, 0x3F, 0x01, n, 0xFF)

# ─── Command Queue + Persistent Worker ───────────────────────────────────────
#
# All VISCA commands go through this queue.
# A single daemon thread drains it one command at a time.
# This prevents parallel TCP connections from racing/crashing.

_cmd_queue   = queue.Queue(maxsize=32)   # max 32 pending commands, oldest dropped if full
_last_cmd    = None                       # for debounce
_last_cmd_ts = 0.0
DEBOUNCE_MS  = 80                         # drop duplicate commands within 80ms

_camera_sock    = None                    # persistent socket to camera
_camera_sock_lock = threading.Lock()


def _get_camera_socket():
    """Return existing socket or create a new one."""
    global _camera_sock
    with _camera_sock_lock:
        if _camera_sock is not None:
            return _camera_sock
        try:
            s = socket.create_connection((camera_ip, camera_port), timeout=3)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # no nagle
            _camera_sock = s
            log.info("Camera socket connected to %s:%d", camera_ip, camera_port)
            _set_state("connection", "Connected")
            return s
        except Exception as e:
            log.error("Camera connect failed: %s", e)
            _set_state("connection", "Disconnected")
            return None


def _close_camera_socket():
    """Close and clear the persistent socket."""
    global _camera_sock
    with _camera_sock_lock:
        if _camera_sock is not None:
            try:
                _camera_sock.close()
            except Exception:
                pass
            _camera_sock = None
            log.info("Camera socket closed")


def _queue_worker():
    """
    Single background thread that drains _cmd_queue.
    Sends each command over the persistent socket.
    Reconnects automatically if the socket drops.
    """
    while True:
        item = _cmd_queue.get()          # blocks until a command arrives
        if item is None:                 # None is the shutdown sentinel
            break

        command, stop_cmd, stop_after_ms = item

        # ── Send command ──────────────────────────────────────────────────
        for attempt in range(2):         # retry once on failure
            sock = _get_camera_socket()
            if sock is None:
                break                    # camera unreachable, skip

            try:
                sock.sendall(command)
                log.debug("TX: %s", command.hex(' ').upper())

                if stop_cmd is not None and stop_after_ms > 0:
                    time.sleep(stop_after_ms / 1000.0)
                    sock.sendall(stop_cmd)
                    log.debug("TX stop: %s", stop_cmd.hex(' ').upper())

                break                    # success — exit retry loop

            except OSError as e:
                log.warning("Send error (attempt %d): %s", attempt + 1, e)
                _close_camera_socket()  # force reconnect on next attempt

        _cmd_queue.task_done()


def send_async(command, stop_cmd=None, stop_after_ms=0):
    """
    Enqueue a VISCA command for the worker thread.
    Applies debounce — identical commands within DEBOUNCE_MS are dropped.
    If queue is full, oldest item is dropped to make room.
    """
    global _last_cmd, _last_cmd_ts

    now = time.monotonic() * 1000        # ms

    # Debounce: drop if same command received too quickly
    if bytes(command) == _last_cmd and (now - _last_cmd_ts) < DEBOUNCE_MS:
        log.debug("Debounced duplicate command: %s", command.hex(' ').upper())
        return

    _last_cmd    = bytes(command)
    _last_cmd_ts = now

    try:
        _cmd_queue.put_nowait((command, stop_cmd, stop_after_ms))
    except queue.Full:
        # Queue full — drop oldest, add new
        try:
            _cmd_queue.get_nowait()
        except queue.Empty:
            pass
        try:
            _cmd_queue.put_nowait((command, stop_cmd, stop_after_ms))
        except queue.Full:
            pass
        log.warning("Command queue full — oldest command dropped")


# Start the single worker thread
_worker_thread = threading.Thread(target=_queue_worker, daemon=True, name="visca-worker")
_worker_thread.start()

# ─── State Helpers ────────────────────────────────────────────────────────────

def _set_state(key, value):
    try:
        client.stateUpdate(f"{PLUGIN_ID}.state.{key}", value)
    except Exception:
        pass

def _set_action(label):
    _set_state("last_action", label)
    log.info("Action: %s", label)

# ─── Connection Test ──────────────────────────────────────────────────────────

def test_connection():
    """Close and re-open camera socket to verify reachability."""
    _close_camera_socket()
    sock = _get_camera_socket()
    if sock is None:
        _set_state("connection", "Disconnected")

# ─── Settings Parser ──────────────────────────────────────────────────────────

def apply_settings(settings):
    global camera_ip, camera_port, pan_speed, zoom_speed

    if isinstance(settings, dict):
        settings = [settings]

    changed = False
    for item in settings:
        if not isinstance(item, dict):
            continue
        for key, value in item.items():
            key   = str(key).strip()
            value = str(value).strip()
            if key == "Camera IP" and value:
                if value != camera_ip:
                    camera_ip = value
                    changed = True
                    log.info("Camera IP → %s", camera_ip)
            elif key == "Camera Port":
                try:
                    p = int(value)
                    if p != camera_port:
                        camera_port = p
                        changed = True
                        log.info("Camera Port → %d", camera_port)
                except ValueError:
                    pass
            elif key == "Pan/Tilt Speed":
                try:
                    pan_speed = int(value)
                except ValueError:
                    pass
            elif key == "Zoom Speed":
                try:
                    zoom_speed = int(value)
                except ValueError:
                    pass

    if changed:
        # IP or port changed — reset socket so next command reconnects
        _close_camera_socket()

    threading.Thread(target=test_connection, daemon=True).start()

# ─── Touch Portal Handlers ────────────────────────────────────────────────────

@client.on(TP.TYPES.onConnect)
def on_connect(data):
    log.info("Connected to Touch Portal v%s", data.get("tpVersionString", "?"))
    _set_state("connection", "Connecting...")
    if "settings" in data:
        apply_settings(data["settings"])
    else:
        threading.Thread(target=test_connection, daemon=True).start()


@client.on(TP.TYPES.onSettingUpdate)
def on_settings(data):
    settings = data.get("values", data)
    apply_settings(settings)


@client.on(TP.TYPES.onAction)
def on_action(data):
    action_id   = data.get("actionId", "")
    action_data = {d["id"]: d["value"] for d in data.get("data", [])}
    held        = data.get("held", False)

    def spd(key, default):
        try:
            return int(action_data.get(key, default))
        except (ValueError, TypeError):
            return default

    if action_id == f"{PLUGIN_ID}.pan_left":
        send_async(cmd_pan_left(spd(f"{PLUGIN_ID}.pan_left.speed", pan_speed)),
                   VISCA_STOP, 0 if held else 600)
        _set_action("Pan Left")

    elif action_id == f"{PLUGIN_ID}.pan_right":
        send_async(cmd_pan_right(spd(f"{PLUGIN_ID}.pan_right.speed", pan_speed)),
                   VISCA_STOP, 0 if held else 600)
        _set_action("Pan Right")

    elif action_id == f"{PLUGIN_ID}.tilt_up":
        send_async(cmd_tilt_up(spd(f"{PLUGIN_ID}.tilt_up.speed", pan_speed)),
                   VISCA_STOP, 0 if held else 600)
        _set_action("Tilt Up")

    elif action_id == f"{PLUGIN_ID}.tilt_down":
        send_async(cmd_tilt_down(spd(f"{PLUGIN_ID}.tilt_down.speed", pan_speed)),
                   VISCA_STOP, 0 if held else 600)
        _set_action("Tilt Down")

    elif action_id == f"{PLUGIN_ID}.zoom_in":
        send_async(cmd_zoom_in(spd(f"{PLUGIN_ID}.zoom_in.speed", zoom_speed)),
                   VISCA_ZOOM_STOP, 0 if held else 600)
        _set_action("Zoom In")

    elif action_id == f"{PLUGIN_ID}.zoom_out":
        send_async(cmd_zoom_out(spd(f"{PLUGIN_ID}.zoom_out.speed", zoom_speed)),
                   VISCA_ZOOM_STOP, 0 if held else 600)
        _set_action("Zoom Out")

    elif action_id == f"{PLUGIN_ID}.stop":
        send_async(VISCA_STOP)
        send_async(VISCA_ZOOM_STOP)
        _set_action("Stop")

    elif action_id == f"{PLUGIN_ID}.preset_recall":
        num = action_data.get(f"{PLUGIN_ID}.preset_recall.number", "1")
        send_async(cmd_preset_recall(num))
        _set_action(f"Recall Preset {num}")

    elif action_id == f"{PLUGIN_ID}.preset_save":
        num = action_data.get(f"{PLUGIN_ID}.preset_save.number", "1")
        send_async(cmd_preset_save(num))
        _set_action(f"Saved Preset {num}")

    elif action_id == f"{PLUGIN_ID}.focus_near":
        s = spd(f"{PLUGIN_ID}.focus_near.speed", 4)
        send_async(cmd_focus_near(s), VISCA_FOCUS_STOP, 0 if held else 600)
        _set_action("Focus Near")

    elif action_id == f"{PLUGIN_ID}.focus_far":
        s = spd(f"{PLUGIN_ID}.focus_far.speed", 4)
        send_async(cmd_focus_far(s), VISCA_FOCUS_STOP, 0 if held else 600)
        _set_action("Focus Far")

    elif action_id == f"{PLUGIN_ID}.focus_auto":
        mode = action_data.get(f"{PLUGIN_ID}.focus_auto.mode", "On")
        if mode == "On":
            send_async(VISCA_FOCUS_AUTO)
            _set_action("Auto Focus On")
        else:
            send_async(VISCA_FOCUS_MANUAL)
            _set_action("Auto Focus Off")

    else:
        log.warning("Unknown action: %s", action_id)


@client.on(TP.TYPES.onHold_up)
def on_hold_release(data):
    action_id = data.get("actionId", "")
    if any(x in action_id for x in ["pan_left", "pan_right", "tilt_up", "tilt_down"]):
        send_async(VISCA_STOP)
    elif any(x in action_id for x in ["zoom_in", "zoom_out"]):
        send_async(VISCA_ZOOM_STOP)
    elif any(x in action_id for x in ["focus_near", "focus_far"]):
        send_async(VISCA_FOCUS_STOP)


@client.on(TP.TYPES.onShutdown)
def on_shutdown(data):
    log.info("Touch Portal shutdown received — cleaning up.")
    _cmd_queue.put(None)       # signal worker to stop
    _close_camera_socket()
    sys.exit(0)


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        log.info("Connecting to Touch Portal...")
        client.connect()
    except KeyboardInterrupt:
        log.info("Stopped by user.")
        _cmd_queue.put(None)
        _close_camera_socket()
    except Exception as e:
        log.exception("Fatal: %s", e)
        sys.exit(1)
