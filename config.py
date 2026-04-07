"""
MousePal — Configuration
Thread-safe JSON config with defaults and deep-merge on load.
"""

import json
import threading
import copy
from pathlib import Path


DEFAULTS = {
    "version": 1,
    "active_profile": "Everyday",
    "auto_start": True,
    "notifications_enabled": True,
    "language": "en",
    "profile_lock": False,
    "first_run_complete": False,
    "profiles": {
        "Precision": {"speed": 5, "acceleration": False, "scroll_lines": 3, "double_click_ms": 500, "cursor_size": 1, "hotkey": "ctrl+alt+1"},
        "Everyday": {"speed": 10, "acceleration": True, "scroll_lines": 3, "double_click_ms": 400, "cursor_size": 1, "hotkey": "ctrl+alt+2"},
        "Gaming": {"speed": 15, "acceleration": False, "scroll_lines": 5, "double_click_ms": 300, "cursor_size": 1, "hotkey": "ctrl+alt+3"},
    },
    "cursor_scheme": "default",
    "cursor_colour": "white",
    "magnifier_zoom": 2.0,
    "find_cursor_hotkey": "ctrl+alt+f",
    "magnifier_hotkey": "ctrl+alt+m",
    "click_stats": {},
    "stats": {},
}


def _get_config_dir():
    """Get the config directory — uses AppData on Windows."""
    import os
    appdata = os.environ.get("APPDATA")
    if appdata:
        config_dir = Path(appdata) / "MousePal"
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir
    return Path(__file__).parent


class Config:
    def __init__(self, config_dir=None):
        if config_dir is None:
            config_dir = _get_config_dir()
        self._path = Path(config_dir) / "config.json"
        self._lock = threading.Lock()
        self._data = {}
        self.load()

    def load(self):
        with self._lock:
            if self._path.exists():
                try:
                    with open(self._path, "r", encoding="utf-8") as f:
                        loaded = json.load(f)
                    self._data = self._deep_merge(copy.deepcopy(DEFAULTS), loaded)
                except (json.JSONDecodeError, OSError):
                    self._data = copy.deepcopy(DEFAULTS)
            else:
                self._data = copy.deepcopy(DEFAULTS)
            self._save_unlocked()

    def save(self):
        with self._lock:
            self._save_unlocked()

    def _save_unlocked(self):
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)

    def get(self, key, default=None):
        with self._lock:
            return copy.deepcopy(self._data.get(key, default))

    def set(self, key, value):
        with self._lock:
            self._data[key] = value
            self._save_unlocked()

    def get_profile(self, name):
        with self._lock:
            profiles = self._data.get("profiles", {})
            profile = profiles.get(name)
            return copy.deepcopy(profile) if profile else None

    def set_profile(self, name, profile_data):
        with self._lock:
            if "profiles" not in self._data:
                self._data["profiles"] = {}
            self._data["profiles"][name] = profile_data
            self._save_unlocked()

    def get_all_profiles(self):
        with self._lock:
            return copy.deepcopy(self._data.get("profiles", {}))

    def get_active_profile(self):
        return self.get("active_profile", "Everyday")

    def set_active_profile(self, name):
        self.set("active_profile", name)

    @staticmethod
    def _deep_merge(base, override):
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = Config._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
