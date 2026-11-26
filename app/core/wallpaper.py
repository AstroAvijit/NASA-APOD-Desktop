"""Linux wallpaper operations."""
from pathlib import Path

from app.platform.linux import get_current_wallpaper as _get_current_wallpaper
from app.platform.linux import set_wallpaper as _set_wallpaper


def apply_wallpaper(image_path: Path) -> None:
    """Apply an image using the supported Linux desktop integration."""
    _set_wallpaper(image_path)


def get_current_wallpaper() -> Path | None:
    """Return the current wallpaper path when it can be determined."""
    current = _get_current_wallpaper()
    return Path(current) if current else None
