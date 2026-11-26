"""Linux wallpaper integration (GNOME first; KDE best-effort)."""
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlparse
from app.platform import WallpaperError

def _gsettings_executable() -> str:
    system_gsettings = Path("/usr/bin/gsettings")
    if system_gsettings.is_file():
        return str(system_gsettings)
    executable = shutil.which("gsettings")
    if executable:
        return executable
    raise WallpaperError("gsettings was not found on this system.")

def _gnome_desktop() -> bool:
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    session = os.environ.get("DESKTOP_SESSION", "").lower()
    return "gnome" in desktop or "ubuntu" in session

def get_current_wallpaper() -> str | None:
    if not _gnome_desktop():
        return None
    schema = "org.gnome.desktop.background"
    executable = _gsettings_executable()
    values = []
    for key in ("picture-uri", "picture-uri-dark"):
        result = subprocess.run(
            [executable, "get", schema, key], capture_output=True, text=True
        )
        if result.returncode != 0:
            raise WallpaperError(result.stderr.strip() or f"Could not read GNOME {key}.")
        uri = result.stdout.strip().strip("'\"")
        if not uri.startswith("file://"):
            return None
        values.append(unquote(urlparse(uri).path))
    # Treat a mismatch as not correctly applied; set_wallpaper() updates both.
    if values[0] != values[1]:
        return None
    return values[0]

def set_wallpaper(image_path: Path) -> None:
    image_path = image_path.resolve()
    if not image_path.is_file():
        raise WallpaperError(f"Wallpaper image does not exist: {image_path}")
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    if _gnome_desktop():
        uri = image_path.as_uri()
        executable = _gsettings_executable()
        for key in ("picture-uri", "picture-uri-dark"):
            result = subprocess.run(
                [executable, "set", "org.gnome.desktop.background", key, uri],
                capture_output=True, text=True
            )
            if result.returncode != 0:
                raise WallpaperError(result.stderr.strip() or f"Failed to update {key}.")
        if get_current_wallpaper() != str(image_path):
            raise WallpaperError("GNOME did not accept the requested wallpaper setting.")
        return
    if "kde" in desktop or "plasma" in desktop:
        plasma = shutil.which("plasma-apply-wallpaperimage")
        if not plasma:
            raise WallpaperError("KDE wallpaper utility was not found.")
        result = subprocess.run([plasma, str(image_path)], capture_output=True, text=True)
        if result.returncode != 0:
            raise WallpaperError(result.stderr.strip() or "KDE wallpaper update failed.")
        return
    raise WallpaperError("Unsupported Linux desktop. GNOME and KDE Plasma are currently supported.")
