"""
MousePal — Cursor Finder
Animated shrinking circle overlay to highlight cursor position.
"""

import ctypes
import ctypes.wintypes


class CursorFinder:
    def __init__(self, root):
        self._root = root
        self._overlay = None
        self._canvas = None
        self._frame = 0
        self._total_frames = 20
        self._interval_ms = 50  # 50ms per frame = 1 second total

    def show(self):
        """Show the cursor finder. Safe to call from any thread."""
        if self._root:
            self._root.after(0, self._do_show)

    def _do_show(self):
        """Create and animate the cursor highlight overlay."""
        import tkinter as tk

        # Get cursor position
        pt = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        cx, cy = pt.x, pt.y

        # Clean up previous overlay if still visible
        if self._overlay and self._overlay.winfo_exists():
            self._overlay.destroy()

        size = 240
        half = size // 2

        self._overlay = tk.Toplevel(self._root)
        self._overlay.overrideredirect(True)
        self._overlay.attributes("-topmost", True)
        self._overlay.attributes("-transparentcolor", "black")
        self._overlay.geometry(f"{size}x{size}+{cx - half}+{cy - half}")

        self._canvas = tk.Canvas(self._overlay, width=size, height=size,
                                  bg="black", highlightthickness=0)
        self._canvas.pack()

        self._frame = 0
        self._animate()

    def _animate(self):
        """Draw one frame of the shrinking circle animation."""
        if self._frame >= self._total_frames:
            if self._overlay and self._overlay.winfo_exists():
                self._overlay.destroy()
            return

        self._canvas.delete("all")

        progress = self._frame / self._total_frames
        radius = int(100 * (1 - progress))
        alpha_hex = format(int(255 * (1 - progress)), "02x")

        cx, cy = 120, 120

        # Outer ring
        if radius > 5:
            colour = f"#ff{alpha_hex}00"  # orange fading
            try:
                self._canvas.create_oval(
                    cx - radius, cy - radius, cx + radius, cy + radius,
                    outline=colour, width=4)
            except Exception:
                self._canvas.create_oval(
                    cx - radius, cy - radius, cx + radius, cy + radius,
                    outline="#ff8800", width=4)

        # Inner ring
        inner_r = max(0, radius - 20)
        if inner_r > 3:
            try:
                self._canvas.create_oval(
                    cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
                    outline="#ffcc00", width=2)
            except Exception:
                pass

        self._frame += 1
        self._root.after(self._interval_ms, self._animate)
