"""
MousePal — Profile Management
Switches between named mouse profiles.
"""

import threading
import mouse


class ProfileManager:
    def __init__(self, config):
        self.config = config
        self._lock = threading.Lock()
        self.on_switch = None
        self.on_lock_change = None

    def switch(self, profile_name, force=False):
        """Switch to a named profile. Returns True on success."""
        with self._lock:
            if not force and self.config.get("profile_lock", False):
                return False

            # Manual switch auto-locks
            if force and not self.config.get("profile_lock", False):
                self.config.set("profile_lock", True)
                if self.on_lock_change:
                    try:
                        self.on_lock_change(True)
                    except Exception:
                        pass

            profile = self.config.get_profile(profile_name)
            if profile is None:
                return False

            success = mouse.apply_profile(profile)

            if success:
                self.config.set_active_profile(profile_name)
                if self.on_switch:
                    try:
                        self.on_switch(profile_name)
                    except Exception:
                        pass

            return success

    def get_active(self):
        return self.config.get_active_profile()

    def get_profile_names(self):
        return list(self.config.get_all_profiles().keys())

    def is_locked(self):
        return self.config.get("profile_lock", False)

    def toggle_lock(self):
        locked = not self.config.get("profile_lock", False)
        self.config.set("profile_lock", locked)
        if self.on_lock_change:
            try:
                self.on_lock_change(locked)
            except Exception:
                pass
        return locked
