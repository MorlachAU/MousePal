"""
MousePal — Click Counter
Low-level mouse hook to count left/right/middle clicks.
"""

import ctypes
import ctypes.wintypes
import threading
import datetime


WH_MOUSE_LL = 14
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207
WM_QUIT = 0x0012

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32

HOOKPROC = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int,
                             ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM)


class ClickCounter:
    def __init__(self, config):
        self.config = config
        self._left = 0
        self._right = 0
        self._middle = 0
        self._lock = threading.Lock()
        self._hook = None
        self._hook_proc = None  # prevent GC
        self._thread = None
        self._thread_id = None
        self._stop_event = threading.Event()
        self._save_thread = None

    def start(self):
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_hook, daemon=True)
        self._thread.start()
        self._save_thread = threading.Thread(target=self._save_loop, daemon=True)
        self._save_thread.start()

    def stop(self):
        self._stop_event.set()
        # Post WM_QUIT to break GetMessage loop
        if self._thread_id:
            _user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._save_counts()

    def _hook_callback(self, nCode, wParam, lParam):
        if nCode >= 0:
            with self._lock:
                if wParam == WM_LBUTTONDOWN:
                    self._left += 1
                elif wParam == WM_RBUTTONDOWN:
                    self._right += 1
                elif wParam == WM_MBUTTONDOWN:
                    self._middle += 1
        return _user32.CallNextHookEx(self._hook, nCode, wParam, lParam)

    def _run_hook(self):
        self._thread_id = _kernel32.GetCurrentThreadId()
        self._hook_proc = HOOKPROC(self._hook_callback)
        self._hook = _user32.SetWindowsHookExW(
            WH_MOUSE_LL, self._hook_proc,
            _kernel32.GetModuleHandleW(None), 0)

        if not self._hook:
            return

        msg = ctypes.wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))

        _user32.UnhookWindowsHookEx(self._hook)

    def _save_loop(self):
        while not self._stop_event.is_set():
            self._stop_event.wait(60)
            if not self._stop_event.is_set():
                self._save_counts()

    def _save_counts(self):
        with self._lock:
            if self._left == 0 and self._right == 0 and self._middle == 0:
                return
            left, right, middle = self._left, self._right, self._middle
            self._left = self._right = self._middle = 0

        today = datetime.date.today().isoformat()
        click_stats = self.config.get("click_stats", {})
        if today not in click_stats:
            click_stats[today] = {"left": 0, "right": 0, "middle": 0}
        day = click_stats[today]
        day["left"] = day.get("left", 0) + left
        day["right"] = day.get("right", 0) + right
        day["middle"] = day.get("middle", 0) + middle

        # Keep last 30 days
        cutoff = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
        click_stats = {k: v for k, v in click_stats.items() if k >= cutoff}
        self.config.set("click_stats", click_stats)

    def get_today(self):
        today = datetime.date.today().isoformat()
        stats = self.config.get("click_stats", {}).get(today, {})
        with self._lock:
            return {
                "left": stats.get("left", 0) + self._left,
                "right": stats.get("right", 0) + self._right,
                "middle": stats.get("middle", 0) + self._middle,
            }

    def get_week(self):
        click_stats = self.config.get("click_stats", {})
        week_ago = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
        totals = {"left": 0, "right": 0, "middle": 0}
        for date_str, day in click_stats.items():
            if date_str >= week_ago:
                totals["left"] += day.get("left", 0)
                totals["right"] += day.get("right", 0)
                totals["middle"] += day.get("middle", 0)
        # Add unsaved current session
        with self._lock:
            totals["left"] += self._left
            totals["right"] += self._right
            totals["middle"] += self._middle
        return totals
