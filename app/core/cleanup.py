"""Prune old APOD images while retaining a small recovery history."""
from pathlib import Path
import logging
from app.paths import IMAGE_DIR

log = logging.getLogger(__name__)

def remove_old_wallpapers(current_file: Path, directory: Path = IMAGE_DIR,
                          keep_count: int = 3) -> list[Path]:
    """Keep the active image and the two most recent previous APODs."""
    current = current_file.resolve()
    removed = []
    if not directory.exists():
        return removed
    candidates = sorted(
        (p for p in directory.iterdir()
         if p.is_file() and p.name.startswith("APOD_") and p.resolve() != current),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    # Current image plus keep_count-1 previous images form the recovery set.
    for candidate in candidates[max(0, keep_count - 1):]:
        try:
            candidate.unlink()
            removed.append(candidate)
            log.info("Removed expired APOD wallpaper: %s", candidate)
        except OSError:
            log.exception("Could not remove old wallpaper: %s", candidate)
    return removed
