"""
MousePal — Settings Window
"""

import threading
import customtkinter as ctk
import mouse
import autostart


class SettingsWindow:
    def __init__(self, config, profile_manager):
        self.config = config
        self.pm = profile_manager
        self.hk = None
        self.stats = None
        self.click_counter = None
        self._on_profiles_changed = None
        self._root = None
        self._window = None

    def init_root(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self._root = ctk.CTk()
        self._root.withdraw()
        self._root.title("MousePal")
        return self._root

    def show(self):
        if self._root:
            self._root.after(0, self._create_or_focus)

    def _load_header_logo(self, parent):
        from pathlib import Path
        from PIL import Image, ImageTk
        logo_path = Path(__file__).parent.parent / "assets" / "mousewheel_logo.png"
        try:
            if logo_path.exists():
                logo = Image.open(str(logo_path)).convert("RGBA")
                logo = logo.resize((32, 32), Image.LANCZOS)
                self._header_logo_img = ImageTk.PhotoImage(logo)
                ctk.CTkLabel(parent, image=self._header_logo_img, text="").pack(side="left", padx=(5, 8))
            ctk.CTkLabel(parent, text="MousePal",
                          font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
            ctk.CTkLabel(parent, text="by MouseWheel Digital",
                          text_color="gray", font=ctk.CTkFont(size=11)).pack(side="left", padx=(8, 0))
        except Exception:
            ctk.CTkLabel(parent, text="MousePal",
                          font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=5)

    def _create_or_focus(self):
        if self._window and self._window.winfo_exists():
            self._window.focus_force()
            self._window.lift()
            return
        self._create_window()

    def _create_window(self):
        self._window = ctk.CTkToplevel(self._root)
        self._window.title("MousePal — Settings")
        self._window.geometry("550x620")
        self._window.resizable(False, False)
        self._window.attributes("-topmost", True)
        self._window.after(200, lambda: self._window.attributes("-topmost", False))

        header = ctk.CTkFrame(self._window, height=40, fg_color="transparent")
        header.pack(padx=10, pady=(8, 0), fill="x")
        self._load_header_logo(header)

        tabs = ctk.CTkTabview(self._window, width=520, height=430)
        tabs.pack(padx=10, pady=(0, 10), fill="both", expand=True)

        self._build_profiles_tab(tabs.add("Profiles"))
        self._build_stats_tab(tabs.add("Stats"))
        self._build_general_tab(tabs.add("General"))
        self._build_about_tab(tabs.add("About"))

    # ── Profiles Tab ───────────────────────────────────────

    def _build_profiles_tab(self, tab):
        self._profiles_tab = tab

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(padx=10, pady=(10, 0), fill="x")

        self._selector_frame = ctk.CTkFrame(top, fg_color="transparent")
        self._selector_frame.pack(side="left", fill="x", expand=True)

        names = self.pm.get_profile_names()
        self._selected_profile = ctk.StringVar(value=names[0] if names else "Everyday")

        self._profile_selector = ctk.CTkSegmentedButton(
            self._selector_frame, values=names, variable=self._selected_profile,
            command=self._on_profile_selected)
        self._profile_selector.pack(fill="x")

        btn_frame = ctk.CTkFrame(top, fg_color="transparent")
        btn_frame.pack(side="right", padx=(5, 0))
        ctk.CTkButton(btn_frame, text="+", width=30, command=self._add_profile).pack(side="left", padx=1)
        ctk.CTkButton(btn_frame, text="-", width=30, fg_color="firebrick",
                       command=self._delete_profile).pack(side="left", padx=1)

        # Mouse Speed
        ctk.CTkLabel(tab, text="Mouse Speed (1-20)", anchor="w").pack(padx=15, pady=(10, 0), anchor="w")
        sf = ctk.CTkFrame(tab, fg_color="transparent")
        sf.pack(padx=10, fill="x")
        self._speed_var = ctk.IntVar(value=10)
        self._speed_label = ctk.CTkLabel(sf, text="10", width=35)
        self._speed_label.pack(side="right", padx=5)
        self._speed_slider = ctk.CTkSlider(sf, from_=1, to=20, variable=self._speed_var,
                                            number_of_steps=19,
                                            command=lambda v: self._speed_label.configure(text=str(int(v))))
        self._speed_slider.pack(side="left", fill="x", expand=True, padx=5)

        # Acceleration
        self._accel_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(tab, text="Enhance Pointer Precision (acceleration)",
                       variable=self._accel_var).pack(padx=15, pady=(8, 0), anchor="w")

        # Scroll Lines
        ctk.CTkLabel(tab, text="Scroll Lines (1-20)", anchor="w").pack(padx=15, pady=(8, 0), anchor="w")
        scf = ctk.CTkFrame(tab, fg_color="transparent")
        scf.pack(padx=10, fill="x")
        self._scroll_var = ctk.IntVar(value=3)
        self._scroll_label = ctk.CTkLabel(scf, text="3", width=35)
        self._scroll_label.pack(side="right", padx=5)
        ctk.CTkSlider(scf, from_=1, to=20, variable=self._scroll_var,
                       number_of_steps=19,
                       command=lambda v: self._scroll_label.configure(text=str(int(v)))).pack(
            side="left", fill="x", expand=True, padx=5)

        # Double-Click Speed
        ctk.CTkLabel(tab, text="Double-Click Speed (ms)", anchor="w").pack(padx=15, pady=(8, 0), anchor="w")
        dcf = ctk.CTkFrame(tab, fg_color="transparent")
        dcf.pack(padx=10, fill="x")
        self._dclick_var = ctk.IntVar(value=400)
        self._dclick_label = ctk.CTkLabel(dcf, text="400ms", width=50)
        self._dclick_label.pack(side="right", padx=5)
        ctk.CTkSlider(dcf, from_=200, to=900, variable=self._dclick_var,
                       command=lambda v: self._dclick_label.configure(text=f"{int(v)}ms")).pack(
            side="left", fill="x", expand=True, padx=5)

        # Cursor Size
        ctk.CTkLabel(tab, text="Cursor Size (1-15)", anchor="w").pack(padx=15, pady=(8, 0), anchor="w")
        csf = ctk.CTkFrame(tab, fg_color="transparent")
        csf.pack(padx=10, fill="x")
        self._cursize_var = ctk.IntVar(value=1)
        self._cursize_label = ctk.CTkLabel(csf, text="1", width=35)
        self._cursize_label.pack(side="right", padx=5)
        ctk.CTkSlider(csf, from_=1, to=15, variable=self._cursize_var,
                       number_of_steps=14,
                       command=lambda v: self._cursize_label.configure(text=str(int(v)))).pack(
            side="left", fill="x", expand=True, padx=5)

        # Hotkey
        ctk.CTkLabel(tab, text="Hotkey", anchor="w").pack(padx=15, pady=(8, 0), anchor="w")
        hf = ctk.CTkFrame(tab, fg_color="transparent")
        hf.pack(padx=10, fill="x")
        self._hotkey_var = ctk.StringVar(value="")
        ctk.CTkEntry(hf, textvariable=self._hotkey_var, width=200).pack(side="left", padx=5)
        self._record_btn = ctk.CTkButton(hf, text="Record", width=80, command=self._record_hotkey)
        self._record_btn.pack(side="left", padx=5)

        # Buttons
        btnf = ctk.CTkFrame(tab, fg_color="transparent")
        btnf.pack(padx=10, pady=10, fill="x")
        ctk.CTkButton(btnf, text="Apply Now", width=100,
                       command=self._apply_preview).pack(side="left", padx=5)
        ctk.CTkButton(btnf, text="Save", width=100,
                       command=self._save_profile).pack(side="left", padx=5)
        ctk.CTkButton(btnf, text="Revert to Default", width=130, fg_color="gray30",
                       command=self._revert_profile).pack(side="left", padx=5)

        self._profile_status = ctk.CTkLabel(tab, text="", text_color="gray")
        self._profile_status.pack(padx=15, anchor="w")

        self._on_profile_selected(self._selected_profile.get())

    def _on_profile_selected(self, name):
        profile = self.config.get_profile(name)
        if profile:
            self._speed_var.set(profile.get("speed", 10))
            self._speed_label.configure(text=str(profile.get("speed", 10)))
            self._accel_var.set(profile.get("acceleration", True))
            self._scroll_var.set(profile.get("scroll_lines", 3))
            self._scroll_label.configure(text=str(profile.get("scroll_lines", 3)))
            self._dclick_var.set(profile.get("double_click_ms", 400))
            self._dclick_label.configure(text=f"{profile.get('double_click_ms', 400)}ms")
            self._cursize_var.set(profile.get("cursor_size", 1))
            self._cursize_label.configure(text=str(profile.get("cursor_size", 1)))
            self._hotkey_var.set(profile.get("hotkey", ""))

    def _apply_preview(self):
        profile = {
            "speed": int(self._speed_var.get()),
            "acceleration": self._accel_var.get(),
            "scroll_lines": int(self._scroll_var.get()),
            "double_click_ms": int(self._dclick_var.get()),
            "cursor_size": int(self._cursize_var.get()),
        }
        threading.Thread(target=mouse.apply_profile, args=(profile,), daemon=True).start()
        self._profile_status.configure(text=f"Preview: speed {profile['speed']}")

    def _save_profile(self):
        name = self._selected_profile.get()
        profile = {
            "speed": int(self._speed_var.get()),
            "acceleration": self._accel_var.get(),
            "scroll_lines": int(self._scroll_var.get()),
            "double_click_ms": int(self._dclick_var.get()),
            "cursor_size": int(self._cursize_var.get()),
            "hotkey": self._hotkey_var.get().strip(),
        }
        self.config.set_profile(name, profile)
        if self.hk:
            self.hk.reload()
        if name == self.pm.get_active():
            threading.Thread(target=self.pm.switch, args=(name,), kwargs={"force": True}, daemon=True).start()
        self._profile_status.configure(text=f"Saved {name} profile")

    def _revert_profile(self):
        from config import DEFAULTS
        name = self._selected_profile.get()
        default_profile = DEFAULTS["profiles"].get(name)
        if default_profile:
            self.config.set_profile(name, dict(default_profile))
            self._on_profile_selected(name)
            self._profile_status.configure(text=f"Reverted {name} to defaults")

    def _add_profile(self):
        dialog = ctk.CTkInputDialog(text="Enter profile name:", title="New Profile")
        name = dialog.get_input()
        if not name or not name.strip():
            return
        name = name.strip()
        if self.config.get_profile(name):
            self._profile_status.configure(text=f"Profile '{name}' already exists")
            return
        new_profile = {"speed": 10, "acceleration": True, "scroll_lines": 3,
                        "double_click_ms": 400, "cursor_size": 1, "hotkey": ""}
        self.config.set_profile(name, new_profile)
        self._rebuild_selector(name)
        if self.hk:
            self.hk.reload()
        self._profile_status.configure(text=f"Created profile '{name}'")

    def _delete_profile(self):
        name = self._selected_profile.get()
        profiles = self.config.get_all_profiles()
        if len(profiles) <= 1:
            self._profile_status.configure(text="Cannot delete the last profile")
            return
        if name in profiles:
            del profiles[name]
            self.config.set("profiles", profiles)
        if self.pm.get_active() == name:
            first = list(profiles.keys())[0]
            self.pm.switch(first, force=True)
        remaining = list(profiles.keys())
        self._rebuild_selector(remaining[0] if remaining else "Everyday")
        if self.hk:
            self.hk.reload()
        self._profile_status.configure(text=f"Deleted profile '{name}'")

    def _rebuild_selector(self, select_name=None):
        names = self.pm.get_profile_names()
        self._profile_selector.configure(values=names)
        if select_name and select_name in names:
            self._selected_profile.set(select_name)
        elif names:
            self._selected_profile.set(names[0])
        self._on_profile_selected(self._selected_profile.get())
        if self._on_profiles_changed:
            self._on_profiles_changed()

    def _record_hotkey(self):
        self._record_btn.configure(text="Press keys...", state="disabled")
        def do_record():
            import keyboard as kb
            combo = kb.read_hotkey(suppress=False)
            if self._root:
                self._root.after(0, lambda: self._finish_record(combo))
        threading.Thread(target=do_record, daemon=True).start()

    def _finish_record(self, combo):
        self._hotkey_var.set(combo)
        self._record_btn.configure(text="Record", state="normal")

    # ── Stats Tab ──────────────────────────────────────────

    def _build_stats_tab(self, tab):
        # Click stats
        ctk.CTkLabel(tab, text="Click Stats", anchor="w",
                      font=ctk.CTkFont(weight="bold")).pack(padx=15, pady=(10, 5), anchor="w")

        ctk.CTkLabel(tab, text="Today", anchor="w").pack(padx=15, pady=(5, 2), anchor="w")
        self._click_today_frame = ctk.CTkFrame(tab)
        self._click_today_frame.pack(padx=10, pady=2, fill="x")

        ctk.CTkLabel(tab, text="This Week", anchor="w").pack(padx=15, pady=(10, 2), anchor="w")
        self._click_week_frame = ctk.CTkFrame(tab)
        self._click_week_frame.pack(padx=10, pady=2, fill="x")

        # Profile time
        ctk.CTkLabel(tab, text="Profile Time", anchor="w",
                      font=ctk.CTkFont(weight="bold")).pack(padx=15, pady=(15, 5), anchor="w")

        ctk.CTkLabel(tab, text="Today", anchor="w").pack(padx=15, pady=(5, 2), anchor="w")
        self._today_stats_frame = ctk.CTkFrame(tab)
        self._today_stats_frame.pack(padx=10, pady=2, fill="x")

        ctk.CTkLabel(tab, text="This Week", anchor="w").pack(padx=15, pady=(10, 2), anchor="w")
        self._week_stats_frame = ctk.CTkFrame(tab)
        self._week_stats_frame.pack(padx=10, pady=2, fill="x")

        ctk.CTkButton(tab, text="Refresh Stats", width=120,
                       command=self._refresh_stats).pack(padx=10, pady=10, anchor="w")

        self._refresh_stats()

    def _refresh_stats(self):
        # Click stats
        for frame in [self._click_today_frame, self._click_week_frame]:
            for w in frame.winfo_children():
                w.destroy()

        if self.click_counter:
            today_clicks = self.click_counter.get_today()
            self._draw_click_bar(self._click_today_frame, today_clicks)
            week_clicks = self.click_counter.get_week()
            self._draw_click_bar(self._click_week_frame, week_clicks)

        # Profile time
        bar_colours = {"Precision": "#508CFF", "Everyday": "#32C850", "Gaming": "#DC3232"}

        for frame in [self._today_stats_frame, self._week_stats_frame]:
            for w in frame.winfo_children():
                w.destroy()

        if self.stats:
            today = self.stats.get_today_stats()
            self._draw_profile_bars(self._today_stats_frame, today, bar_colours)
            week = self.stats.get_week_stats()
            self._draw_profile_bars(self._week_stats_frame, week, bar_colours)

    def _draw_click_bar(self, parent, data):
        if not data or all(v == 0 for v in data.values()):
            ctk.CTkLabel(parent, text="No clicks yet", text_color="gray").pack(padx=15, pady=8)
            return
        colours = {"left": "#508CFF", "right": "#32C850", "middle": "#FFB432"}
        max_val = max(data.values()) if data else 1
        for button, count in data.items():
            if count == 0:
                continue
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=2)
            ctk.CTkLabel(row, text=f"{button.title()}", width=50, anchor="w").pack(side="left")
            bar_width = max(10, int(200 * count / max_val)) if max_val > 0 else 10
            bar = ctk.CTkFrame(row, height=18, width=bar_width,
                                fg_color=colours.get(button, "#508CFF"), corner_radius=4)
            bar.pack(side="left", padx=5)
            bar.pack_propagate(False)
            ctk.CTkLabel(row, text=str(count), text_color="gray", width=60).pack(side="left", padx=5)

    def _draw_profile_bars(self, parent, data, colours):
        if not data:
            ctk.CTkLabel(parent, text="No data yet", text_color="gray").pack(padx=15, pady=8)
            return
        max_val = max(data.values()) if data else 1
        for profile, seconds in sorted(data.items(), key=lambda x: -x[1]):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=2)
            duration = self.stats.format_duration(seconds)
            ctk.CTkLabel(row, text=profile, width=60, anchor="w").pack(side="left")
            bar_width = max(10, int(200 * seconds / max_val)) if max_val > 0 else 10
            colour = colours.get(profile, "#6496FF")
            bar = ctk.CTkFrame(row, height=18, width=bar_width, fg_color=colour, corner_radius=4)
            bar.pack(side="left", padx=5)
            bar.pack_propagate(False)
            ctk.CTkLabel(row, text=duration, text_color="gray", width=60).pack(side="left", padx=5)

    # ── General Tab ────────────────────────────────────────

    def _build_general_tab(self, tab):
        self._autostart_var = ctk.BooleanVar(value=self.config.get("auto_start", False))
        ctk.CTkSwitch(tab, text="Start with Windows",
                       variable=self._autostart_var,
                       command=self._on_autostart_toggle).pack(padx=15, pady=(10, 3), anchor="w")

        self._notif_var = ctk.BooleanVar(value=self.config.get("notifications_enabled", True))
        ctk.CTkSwitch(tab, text="Show notifications on profile switch",
                       variable=self._notif_var,
                       command=lambda: self.config.set("notifications_enabled", self._notif_var.get())
                       ).pack(padx=15, pady=3, anchor="w")

        # Language
        lf = ctk.CTkFrame(tab, fg_color="transparent")
        lf.pack(padx=10, pady=(5, 3), fill="x")
        ctk.CTkLabel(lf, text="Language:").pack(side="left", padx=5)
        from i18n import get_available_languages, load_language
        langs = get_available_languages()
        lang_names = [name for code, name in langs]
        lang_codes = [code for code, name in langs]
        current_code = self.config.get("language", "en")
        current_name = next((name for code, name in langs if code == current_code), "English")
        self._lang_var = ctk.StringVar(value=current_name)

        def on_lang_change(name):
            idx = lang_names.index(name) if name in lang_names else 0
            self.config.set("language", lang_codes[idx])
            load_language(lang_codes[idx])

        ctk.CTkOptionMenu(lf, values=lang_names, variable=self._lang_var,
                           width=140, command=on_lang_change).pack(side="left", padx=5)

        # Hotkey info
        ctk.CTkLabel(tab, text="Hotkeys", anchor="w",
                      font=ctk.CTkFont(weight="bold")).pack(padx=15, pady=(10, 2), anchor="w")
        hotkey_info = (
            "Profiles: Ctrl+Alt+1/2/3\n"
            "Find Cursor: Ctrl+Alt+F    Magnifier: Ctrl+Alt+M\n"
            "Speed: Ctrl+Alt+Shift+Up/Down\n"
            "Panic (Everyday): Ctrl+Alt+P    Lock: Ctrl+Alt+L"
        )
        ctk.CTkLabel(tab, text=hotkey_info, justify="left", anchor="w",
                      text_color="gray", font=ctk.CTkFont(size=12)).pack(padx=20, anchor="w")

        # Status
        ctk.CTkLabel(tab, text="Current Status", anchor="w",
                      font=ctk.CTkFont(weight="bold")).pack(padx=15, pady=(10, 2), anchor="w")
        self._status_frame = ctk.CTkFrame(tab)
        self._status_frame.pack(padx=10, pady=2, fill="x")
        self._status_label = ctk.CTkLabel(self._status_frame, text=self._get_status_text(),
                                           justify="left", anchor="w")
        self._status_label.pack(padx=15, pady=6, anchor="w")
        ctk.CTkButton(tab, text="Refresh Status", width=120,
                       command=self._refresh_status).pack(padx=10, pady=3, anchor="w")

        ctk.CTkLabel(tab, text="v1.0.0 — see About tab for more",
                      text_color="gray", font=ctk.CTkFont(size=11)).pack(padx=15, pady=(3, 0), anchor="w")

    def _on_autostart_toggle(self):
        self.config.set("auto_start", self._autostart_var.get())
        autostart.sync_autostart(self.config)

    def _get_status_text(self):
        settings = mouse.get_current_settings()
        active = self.pm.get_active()
        locked = self.pm.is_locked()
        lock_str = " [LOCKED]" if locked else ""
        accel_str = "ON" if settings["acceleration"] else "OFF"
        return (f"Profile: {active}{lock_str}\n"
                f"Speed: {settings['speed']}  |  Acceleration: {accel_str}\n"
                f"Scroll: {settings['scroll_lines']} lines  |  Double-click: {settings['double_click_ms']}ms\n"
                f"Cursor size: {settings['cursor_size']}")

    def _refresh_status(self):
        self._status_label.configure(text=self._get_status_text())

    # ── About Tab ──────────────────────────────────────────

    def _build_about_tab(self, tab):
        from pathlib import Path
        from PIL import Image, ImageTk

        logo_path = Path(__file__).parent.parent / "assets" / "mousewheel_logo.png"
        try:
            if logo_path.exists():
                logo = Image.open(str(logo_path)).convert("RGBA")
                logo = logo.resize((80, 80), Image.LANCZOS)
                self._about_logo_img = ImageTk.PhotoImage(logo)
                ctk.CTkLabel(tab, image=self._about_logo_img, text="").pack(pady=(20, 5))
        except Exception:
            pass

        ctk.CTkLabel(tab, text="MousePal",
                      font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(5, 0))
        ctk.CTkLabel(tab, text="Version 1.0.0",
                      text_color="gray", font=ctk.CTkFont(size=13)).pack(pady=(0, 5))

        ctk.CTkLabel(tab, text="A MouseWheel Digital product",
                      font=ctk.CTkFont(size=13)).pack(pady=(5, 0))
        ctk.CTkLabel(tab, text="Digital products. Built with purpose.",
                      text_color="gray", font=ctk.CTkFont(size=11, slant="italic")).pack(pady=(0, 10))

        links = ctk.CTkFrame(tab, fg_color="transparent")
        links.pack(pady=5)

        ctk.CTkButton(links, text="mousewheeldigital.com", width=180,
                       fg_color="transparent", border_width=1, border_color="gray",
                       command=lambda: __import__("webbrowser").open(
                           "https://www.mousewheeldigital.com/")).pack(pady=3)

        ctk.CTkButton(links, text="Buy Me a Coffee", width=180,
                       fg_color="#FFDD00", text_color="black",
                       command=lambda: __import__("webbrowser").open(
                           "https://buymeacoffee.com/mousewheeldigital")).pack(pady=3)

        ctk.CTkLabel(tab, text="Feedback & Support", anchor="w",
                      font=ctk.CTkFont(weight="bold")).pack(padx=15, pady=(15, 2), anchor="w")

        feedback_frame = ctk.CTkFrame(tab, fg_color="transparent")
        feedback_frame.pack(padx=15, anchor="w")
        ctk.CTkLabel(feedback_frame, text="feedback@mousewheeldigital.com",
                      font=ctk.CTkFont(size=12)).pack(side="left")
        ctk.CTkButton(feedback_frame, text="Copy", width=50, height=24, fg_color="gray30",
                       command=self._copy_feedback_email).pack(side="left", padx=8)

        ctk.CTkButton(tab, text="GitHub: MorlachAU/MousePal", width=240,
                       fg_color="transparent", border_width=1, border_color="gray",
                       command=lambda: __import__("webbrowser").open(
                           "https://github.com/MorlachAU/MousePal")).pack(pady=(10, 5))

        ctk.CTkLabel(tab, text="Built with the assistance of Claude Code by Anthropic",
                      text_color="gray", font=ctk.CTkFont(size=10)).pack(pady=(10, 5))

    def _copy_feedback_email(self):
        if self._root:
            self._root.clipboard_clear()
            self._root.clipboard_append("feedback@mousewheeldigital.com")
