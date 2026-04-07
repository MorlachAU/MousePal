"""
MousePal — Main Entry Point
"""

import atexit
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import mouse
import i18n
from config import Config
from profiles import ProfileManager
from tray import TrayApp
from hotkeys import HotkeyManager
from stats import StatsTracker
from clickcount import ClickCounter
from cursorfinder import CursorFinder
from magnifier import Magnifier
from ui.settings_window import SettingsWindow
from updater import check_for_update
import autostart


def main():
    # 1. Config + language
    config = Config()
    i18n.load_language(config.get("language", "en"))

    # 2. Profile manager
    pm = ProfileManager(config)

    # 3. Settings window (hidden root)
    settings = SettingsWindow(config, pm)
    root = settings.init_root()

    # 4. Stats tracker
    stats = StatsTracker(config)
    stats.start()
    settings.stats = stats

    # 5. Click counter
    click_counter = ClickCounter(config)
    click_counter.start()
    settings.click_counter = click_counter

    # 6. Cursor finder + magnifier (need root for overlays)
    cursor_finder = CursorFinder(root)
    mag = Magnifier(root, config)

    # 7. Quit handler
    def quit_app():
        click_counter.stop()
        stats.stop()
        hk.stop()
        tray.stop()
        root.after(0, root.quit)

    # 8. Tray
    tray = TrayApp(pm, config,
                    on_settings=settings.show,
                    on_quit=quit_app,
                    on_find_cursor=cursor_finder.show,
                    on_magnifier=mag.toggle)

    def on_switch(profile_name):
        tray.update_tooltip(profile_name)
        stats.on_profile_switch(profile_name)

    pm.on_switch = on_switch
    pm.on_lock_change = lambda locked: tray._update_icon()
    settings._on_profiles_changed = tray.refresh_profiles
    tray.start()

    # 9. Hotkeys
    hk = HotkeyManager(pm, config, cursor_finder=cursor_finder, magnifier=mag)
    hk.start()
    settings.hk = hk

    # 10. Autostart
    autostart.sync_autostart(config)

    # 11. Apply last profile
    config.set("profile_lock", False)
    active = config.get_active_profile()
    pm.switch(active, force=True)

    # 12. First-run
    if not config.get("first_run_complete", False):
        root.after(500, lambda: _first_run_dialog(root, config))

    # 13. Update check
    def on_update_check(version, url):
        if version and url:
            root.after(0, lambda: _show_update_notification(root, tray, version, url))

    check_for_update(on_update_check)

    # 14. Mainloop
    root.mainloop()

    # Cleanup
    click_counter.stop()
    stats.stop()
    hk.stop()


def _show_update_notification(root, tray, version, url):
    import customtkinter as ctk
    import webbrowser
    from updater import CURRENT_VERSION

    try:
        tray._icon.notify(f"Version {version} is available", "MousePal Update")
    except Exception:
        pass

    dialog = ctk.CTkToplevel(root)
    dialog.title("Update Available")
    dialog.geometry("360x150")
    dialog.resizable(False, False)
    dialog.attributes("-topmost", True)

    ctk.CTkLabel(dialog, text="Update Available",
                  font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5))
    ctk.CTkLabel(dialog, text=f"MousePal {version} is available.\nYou are running v{CURRENT_VERSION}.",
                  text_color="gray").pack(pady=(0, 10))

    btnf = ctk.CTkFrame(dialog, fg_color="transparent")
    btnf.pack(pady=5)
    ctk.CTkButton(btnf, text="Download", width=100,
                   command=lambda: (webbrowser.open(url), dialog.destroy())).pack(side="left", padx=5)
    ctk.CTkButton(btnf, text="Later", width=80, fg_color="gray30",
                   command=dialog.destroy).pack(side="left", padx=5)


def _first_run_dialog(root, config):
    import customtkinter as ctk
    from PIL import Image, ImageTk

    dialog = ctk.CTkToplevel(root)
    dialog.title("MousePal — Welcome")
    dialog.geometry("420x360")
    dialog.resizable(False, False)
    dialog.attributes("-topmost", True)

    # Branding header
    header = ctk.CTkFrame(dialog, fg_color="transparent")
    header.pack(padx=20, pady=(15, 0))
    try:
        logo_path = Path(__file__).parent / "assets" / "mousewheel_logo.png"
        if logo_path.exists():
            logo = Image.open(str(logo_path)).convert("RGBA")
            logo = logo.resize((48, 48), Image.LANCZOS)
            dialog._logo_img = ImageTk.PhotoImage(logo)
            ctk.CTkLabel(header, image=dialog._logo_img, text="").pack(side="left", padx=(0, 12))
    except Exception:
        pass
    title_frame = ctk.CTkFrame(header, fg_color="transparent")
    title_frame.pack(side="left")
    ctk.CTkLabel(title_frame, text="MousePal",
                  font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w")
    ctk.CTkLabel(title_frame, text="by MouseWheel Digital",
                  text_color="gray", font=ctk.CTkFont(size=12)).pack(anchor="w")

    ctk.CTkLabel(dialog, text="Your cursor's best mate.",
                  text_color="gray").pack(padx=20, pady=(8, 8))

    # System checks
    results_frame = ctk.CTkFrame(dialog)
    results_frame.pack(padx=15, pady=5, fill="both", expand=True)

    checks = []

    # Mouse detection
    devices = mouse.detect_mouse()
    if devices:
        names = ", ".join(d["name"] for d in devices)
        checks.append(("Mouse", names, "green"))
    else:
        checks.append(("Mouse", "No mouse detected", "orange"))

    # Current settings
    settings = mouse.get_current_settings()
    checks.append(("Speed", f"{settings['speed']} (range 1-20)", "green"))
    checks.append(("Acceleration", "ON" if settings["acceleration"] else "OFF", "green"))
    checks.append(("Scroll", f"{settings['scroll_lines']} lines per tick", "green"))

    for name, msg, colour in checks:
        row = ctk.CTkFrame(results_frame, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=3)
        indicator = "OK" if colour == "green" else "!"
        ctk.CTkLabel(row, text=indicator, width=25,
                      text_color=colour, font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkLabel(row, text=f"{name}: {msg}", anchor="w",
                      wraplength=340, justify="left").pack(side="left", padx=5)

    ctk.CTkLabel(dialog, text="Tip: Right-click the tray icon to switch profiles\n"
                  "or press Ctrl+Alt+1/2/3 for quick switching.\n"
                  "Try Ctrl+Alt+F to find your cursor!",
                  text_color="gray", justify="center").pack(padx=20, pady=(5, 2))

    def close():
        config.set("first_run_complete", True)
        dialog.destroy()

    ctk.CTkButton(dialog, text="Got it!", width=120, command=close).pack(pady=(5, 5))
    ctk.CTkLabel(dialog, text="mousewheeldigital.com",
                  text_color="gray", font=ctk.CTkFont(size=10)).pack(pady=(0, 10))


if __name__ == "__main__":
    main()
