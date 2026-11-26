"""Enable or disable launching NASA APOD Desktop when the user logs in on Linux."""
import os
import platform
import sys
from pathlib import Path

APP_ID = "nasa-apod-desktop"

def _entry_script() -> Path:
    return Path(sys.argv[0]).resolve()

def _linux_autostart_file() -> Path:
    return Path.home() / ".config" / "autostart" / f"{APP_ID}.desktop"

def is_launch_at_login_enabled() -> bool:
    if platform.system() != "Linux":
        return False
    return _linux_autostart_file().is_file()

def set_launch_at_login(enabled: bool) -> None:
    if platform.system() != "Linux":
        raise OSError("Launch-at-login is supported only on Linux in this release.")

    target = _linux_autostart_file()
    if not enabled:
        target.unlink(missing_ok=True)
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    if getattr(sys, "frozen", False):
        # AppImage sets APPIMAGE to the stable path of the actual .AppImage file.
        executable = os.environ.get("APPIMAGE") or sys.executable
        command = f'"{executable}" --minimized'
    else:
        command = f'"{sys.executable}" "{_entry_script()}" --minimized'

    target.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=NASA APOD Desktop\n"
        "Comment=Update the desktop wallpaper with NASA APOD\n"
        f"Exec={command}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n",
        encoding="utf-8",
    )
