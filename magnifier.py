"""
MousePal — Magnifier
Small overlay window showing magnified view around cursor.
"""

import ctypes
import ctypes.wintypes


class Magnifier:
    def __init__(self, root, config):
        self._root = root
        self.config = config
        self._overlay = None
        self._canvas = None
        self._photo = None
        self._active = False
        self._update_id = None
        self._window_size = 200

    def toggle(self):
        """Toggle magnifier on/off. Safe to call from any thread."""
        if self._root:
            self._root.after(0, self._do_toggle)

    def _do_toggle(self):
        if self._active:
            self._stop()
        else:
            self._start()

    def is_active(self):
        return self._active

    def _start(self):
        import tkinter as tk

        if self._overlay and self._overlay.winfo_exists():
            self._overlay.destroy()

        self._overlay = tk.Toplevel(self._root)
        self._overlay.overrideredirect(True)
        self._overlay.attributes("-topmost", True)
        self._overlay.geometry(f"{self._window_size}x{self._window_size}+100+100")
        self._overlay.configure(bg="black")

        # Border
        border = tk.Frame(self._overlay, bg="#00c8a0", padx=2, pady=2)
        border.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(border, width=self._window_size - 4,
                                  height=self._window_size - 4,
                                  bg="black", highlightthickness=0)
        self._canvas.pack()

        self._active = True
        self._update()

    def _stop(self):
        self._active = False
        if self._update_id:
            self._root.after_cancel(self._update_id)
            self._update_id = None
        if self._overlay and self._overlay.winfo_exists():
            self._overlay.destroy()
        self._overlay = None

    def _update(self):
        """Capture area around cursor, magnify, display in overlay."""
        if not self._active:
            return

        try:
            from PIL import ImageGrab, ImageTk, Image

            # Get cursor position
            pt = ctypes.wintypes.POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
            cx, cy = pt.x, pt.y

            zoom = self.config.get("magnifier_zoom", 2.0)
            capture_size = int(self._window_size / zoom)
            half = capture_size // 2

            # Capture region around cursor
            bbox = (cx - half, cy - half, cx + half, cy + half)
            screenshot = ImageGrab.grab(bbox)

            # Scale up (nearest neighbour for pixel-perfect zoom)
            magnified = screenshot.resize(
                (self._window_size - 4, self._window_size - 4),
                Image.NEAREST)

            # Display
            self._photo = ImageTk.PhotoImage(magnified)
            self._canvas.delete("all")
            self._canvas.create_image(0, 0, anchor="nw", image=self._photo)

            # Draw crosshair at center
            mid = (self._window_size - 4) // 2
            self._canvas.create_line(mid - 10, mid, mid + 10, mid,
                                      fill="#00c8a0", width=1)
            self._canvas.create_line(mid, mid - 10, mid, mid + 10,
                                      fill="#00c8a0", width=1)

            # Position overlay near cursor (offset to avoid covering the area)
            offset = 30
            self._overlay.geometry(
                f"{self._window_size}x{self._window_size}+{cx + offset}+{cy + offset}")

        except Exception:
            pass

        self._update_id = self._root.after(33, self._update)  # ~30fps
