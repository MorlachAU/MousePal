"""
MousePal — Core Mouse Control
Windows API calls for mouse speed, acceleration, scroll, cursor, and detection.
"""

import ctypes
import ctypes.wintypes
import subprocess
import json
import winreg
import threading

_user32 = ctypes.windll.user32

# SystemParametersInfo constants
SPI_GETMOUSESPEED = 0x0070
SPI_SETMOUSESPEED = 0x0071
SPI_GETMOUSE = 0x0003
SPI_SETMOUSE = 0x0004
SPI_GETWHEELSCROLLLINES = 0x0068
SPI_SETWHEELSCROLLLINES = 0x0069
SPI_SETDOUBLECLICKTIME = 0x0020
SPI_SETCURSORS = 0x0057
SPIF_SENDCHANGE = 0x02
SPIF_UPDATEINIFILE = 0x01

WM_SETTINGCHANGE = 0x001A
HWND_BROADCAST = 0xFFFF


# ============================================================
# Mouse Detection
# ============================================================

def detect_mouse():
    """Detect connected mouse devices. Returns list of {name, manufacturer}."""
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "Get-WmiObject Win32_PointingDevice | Select-Object Name, Manufacturer, PNPDeviceID | ConvertTo-Json"],
            capture_output=True, text=True, timeout=5
        )
        data = json.loads(result.stdout)
        if isinstance(data, dict):
            data = [data]
        devices = []
        for d in data:
            name = d.get("Name", "Unknown")
            mfg = d.get("Manufacturer", "Unknown")
            pnp = d.get("PNPDeviceID", "")
            # Filter out non-physical devices (virtual, remote desktop, etc.)
            if "virtual" not in name.lower() and "remote" not in name.lower():
                devices.append({"name": name, "manufacturer": mfg, "pnp_id": pnp})
        return devices
    except Exception:
        return []


# ============================================================
# Mouse Speed (1-20, default 10)
# ============================================================

def get_mouse_speed():
    """Get current mouse speed (1-20)."""
    speed = ctypes.c_int()
    _user32.SystemParametersInfoW(SPI_GETMOUSESPEED, 0, ctypes.byref(speed), 0)
    return speed.value


def set_mouse_speed(speed):
    """Set mouse speed (1-20). Returns True on success."""
    speed = max(1, min(20, speed))
    return bool(_user32.SystemParametersInfoW(SPI_SETMOUSESPEED, 0, speed, SPIF_SENDCHANGE))


def nudge_mouse_speed(delta):
    """Adjust mouse speed by delta. Returns new value."""
    current = get_mouse_speed()
    new_value = max(1, min(20, current + delta))
    if set_mouse_speed(new_value):
        return new_value
    return current


# ============================================================
# Enhance Pointer Precision (mouse acceleration)
# ============================================================

# SPI_GETMOUSE/SPI_SETMOUSE uses a 3-element int array:
# [threshold1, threshold2, acceleration_enabled]
# Default ON: [6, 10, 1]
# OFF: [0, 0, 0]

class MOUSE_PARAMS(ctypes.Structure):
    _fields_ = [
        ("threshold1", ctypes.c_int),
        ("threshold2", ctypes.c_int),
        ("acceleration", ctypes.c_int),
    ]


def get_acceleration():
    """Get whether Enhance Pointer Precision is enabled."""
    params = MOUSE_PARAMS()
    _user32.SystemParametersInfoW(SPI_GETMOUSE, 0, ctypes.byref(params), 0)
    return params.acceleration != 0


def set_acceleration(enabled):
    """Enable or disable Enhance Pointer Precision. Returns True on success."""
    if enabled:
        params = MOUSE_PARAMS(6, 10, 1)
    else:
        params = MOUSE_PARAMS(0, 0, 0)
    return bool(_user32.SystemParametersInfoW(
        SPI_SETMOUSE, 0, ctypes.byref(params), SPIF_SENDCHANGE | SPIF_UPDATEINIFILE))


# ============================================================
# Scroll Speed (lines per wheel click, 1-100)
# ============================================================

def get_scroll_lines():
    """Get scroll lines per wheel click."""
    lines = ctypes.c_uint()
    _user32.SystemParametersInfoW(SPI_GETWHEELSCROLLLINES, 0, ctypes.byref(lines), 0)
    return lines.value


def set_scroll_lines(lines):
    """Set scroll lines per wheel click (1-100). Returns True on success."""
    lines = max(1, min(100, lines))
    return bool(_user32.SystemParametersInfoW(SPI_SETWHEELSCROLLLINES, lines, None, SPIF_SENDCHANGE))


def nudge_scroll_lines(delta):
    """Adjust scroll lines by delta. Returns new value."""
    current = get_scroll_lines()
    new_value = max(1, min(100, current + delta))
    if set_scroll_lines(new_value):
        return new_value
    return current


# ============================================================
# Double-Click Speed (milliseconds, 200-900)
# ============================================================

def get_double_click_time():
    """Get double-click speed in milliseconds."""
    return _user32.GetDoubleClickTime()


def set_double_click_time(ms):
    """Set double-click speed in milliseconds (200-900). Returns True on success."""
    ms = max(200, min(900, ms))
    return bool(_user32.SystemParametersInfoW(SPI_SETDOUBLECLICKTIME, ms, None, SPIF_SENDCHANGE))


# ============================================================
# Cursor Size (1-15, via Accessibility registry)
# ============================================================

def get_cursor_size():
    """Get current cursor size (1-15)."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"SOFTWARE\Microsoft\Accessibility", 0, winreg.KEY_READ)
        size, _ = winreg.QueryValueEx(key, "CursorSize")
        winreg.CloseKey(key)
        return size
    except (FileNotFoundError, OSError):
        return 1


def set_cursor_size(size):
    """Set cursor size (1-15). Returns True on success."""
    size = max(1, min(15, size))
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"SOFTWARE\Microsoft\Accessibility", 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "CursorSize", 0, winreg.REG_DWORD, size)
        winreg.CloseKey(key)
        # Broadcast setting change so system picks it up
        _user32.SendMessageW(HWND_BROADCAST, WM_SETTINGCHANGE,
                             SPI_SETCURSORS, 0)
        return True
    except OSError:
        return False


def nudge_cursor_size(delta):
    """Adjust cursor size by delta. Returns new value."""
    current = get_cursor_size()
    new_value = max(1, min(15, current + delta))
    if set_cursor_size(new_value):
        return new_value
    return current


# ============================================================
# Combined Profile Application
# ============================================================

def apply_profile(profile):
    """Apply a full mouse profile. profile is a dict with speed, acceleration, etc."""
    set_mouse_speed(profile.get("speed", 10))
    set_acceleration(profile.get("acceleration", True))
    set_scroll_lines(profile.get("scroll_lines", 3))
    set_double_click_time(profile.get("double_click_ms", 400))
    set_cursor_size(profile.get("cursor_size", 1))
    return True


def get_current_settings():
    """Read all current mouse settings. Returns dict."""
    return {
        "speed": get_mouse_speed(),
        "acceleration": get_acceleration(),
        "scroll_lines": get_scroll_lines(),
        "double_click_ms": get_double_click_time(),
        "cursor_size": get_cursor_size(),
    }
