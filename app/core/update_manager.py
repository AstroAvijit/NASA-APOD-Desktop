"""Orchestrates APOD metadata, downloads and wallpaper updates."""
import json
import logging
import os
from datetime import date as date_type
from dataclasses import dataclass
from pathlib import Path

from app.core.apod_api import ApodApiClient, ApodApiError
from app.core.cleanup import remove_old_wallpapers
from app.core.downloader import download_image, DownloadError
from app.core.models import UpdateResult
from app.core.wallpaper import apply_wallpaper, get_current_wallpaper
from app.paths import SETTINGS_FILE, ensure_directories
from app.platform import WallpaperError

log = logging.getLogger(__name__)

def _normalise_path(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))

@dataclass
class UpdateManager:
    api: ApodApiClient | None = None

    def __post_init__(self):
        if self.api is None:
            self.api = ApodApiClient()

    def _read_settings(self) -> dict:
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _write_settings(self, settings: dict) -> None:
        ensure_directories()
        temporary = SETTINGS_FILE.with_suffix(".tmp")
        temporary.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        temporary.replace(SETTINGS_FILE)

    def _find_cached_image(self, settings: dict) -> Path | None:
        """Find the last known APOD image, falling back to a valid local copy.

        This path is deliberately independent of the network so a cold/offline
        startup can restore the desktop before contacting NASA.
        """
        from PIL import Image

        def is_valid_image(candidate: Path) -> bool:
            try:
                with Image.open(candidate) as image:
                    image.verify()
                return True
            except Exception:
                log.warning("Ignoring invalid cached APOD image: %s", candidate)
                return False

        saved_path = settings.get("last_image_path")
        if saved_path:
            candidate = Path(saved_path).expanduser()
            if candidate.is_file() and is_valid_image(candidate):
                return candidate.resolve()

        # Recover from a stale settings path using the newest cached APOD.
        from app.paths import IMAGE_DIR
        if IMAGE_DIR.is_dir():
            candidates = sorted(
                (p for p in IMAGE_DIR.glob("APOD_*") if p.is_file()),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            for candidate in candidates:
                if is_valid_image(candidate):
                    log.warning("Recovered cached APOD image from disk: %s", candidate)
                    return candidate.resolve()
        return None

    def restore_saved_wallpaper(self) -> bool:
        """Restore the last successful local APOD without requiring internet.

        Returns True only when a valid cached image is confirmed as the active
        wallpaper. If no APOD has ever been cached, the user's wallpaper is
        left completely untouched.
        """
        settings = self._read_settings()
        image_path = self._find_cached_image(settings)
        if image_path is None:
            log.info("No cached APOD image is available; leaving current wallpaper untouched.")
            return False

        current = get_current_wallpaper()
        if current is not None and _normalise_path(current) == _normalise_path(image_path):
            log.info("Cached APOD wallpaper is already active: %s", image_path)
            return True

        log.info("Restoring cached APOD wallpaper: %s", image_path)
        apply_wallpaper(image_path)
        actual = get_current_wallpaper()
        if actual is None or _normalise_path(actual) != _normalise_path(image_path):
            raise WallpaperError("Could not verify restoration of the cached APOD wallpaper.")

        # Repair settings if we recovered from a stale/missing settings path.
        settings["last_image_path"] = str(image_path)
        self._write_settings(settings)
        log.info("Cached APOD wallpaper restoration succeeded.")
        return True

    def update_wallpaper(self, force: bool = False) -> UpdateResult:
        """Restore local wallpaper first, then attempt the network update.

        Network/API/download failures never clear or replace the cached image.
        """
        restored = False
        try:
            # Always restore the locally saved wallpaper first. This operation
            # does not need the network and must happen on every application start.
            try:
                restored = self.restore_saved_wallpaper()
            except (WallpaperError, OSError, RuntimeError):
                # Do not replace the existing desktop background if restoration
                # itself fails. The NASA check may still proceed below.
                log.exception("Could not restore cached APOD at startup.")

            settings = self._read_settings()
            system_date = date_type.today().isoformat()

            # Check NASA at most once per local calendar date. A failed network
            # request is deliberately NOT recorded, so the next launch/manual
            # check can try again. force=True bypasses this daily guard.
            if not force and settings.get("last_checked_system_date") == system_date:
                message = f"APOD for {system_date} has already been checked today. Keeping the saved wallpaper."
                log.info(message)
                return UpdateResult(restored, message)

            item = self.api.fetch()
            if item.media_type != "image" or not item.image_url:
                # NASA successfully responded, even though today's entry is not
                # a still image. Avoid repeatedly querying on every startup.
                settings["last_checked_system_date"] = system_date
                self._write_settings(settings)
                message = "Today's APOD is not a downloadable image. Existing wallpaper retained."
                return UpdateResult(restored, message, item)

            image_path = self._find_cached_image(settings)
            current_wallpaper = get_current_wallpaper()
            if (
                not force and image_path is not None and current_wallpaper is not None
                and _normalise_path(current_wallpaper) == _normalise_path(image_path)
                and settings.get("last_successful_date") == item.date
            ):
                # This is a successful check for the current system date too.
                # Persist it so subsequent launches skip the NASA request.
                settings["last_checked_system_date"] = system_date
                self._write_settings(settings)
                return UpdateResult(True, f"Today's APOD ({item.date}) is already applied.", item)

            # Download into a temporary file, validate it, then atomically move
            # it into place. The previous wallpaper remains available throughout.
            if image_path is None or settings.get("last_successful_date") != item.date:
                new_image_path = download_image(item.image_url, item.date)
            else:
                new_image_path = image_path

            apply_wallpaper(new_image_path)
            actual_wallpaper = get_current_wallpaper()
            if (
                actual_wallpaper is None
                or _normalise_path(actual_wallpaper) != _normalise_path(new_image_path)
            ):
                raise WallpaperError(
                    "Wallpaper application could not be verified. "
                    "The previous cached wallpaper has been retained."
                )

            settings["last_successful_date"] = item.date
            settings["last_checked_system_date"] = system_date
            settings["last_image_path"] = str(new_image_path)
            settings["last_title"] = item.title
            self._write_settings(settings)
            # Keep recent successful files as a recovery buffer. This is
            # especially useful if the desktop session briefly reverts to an
            # older URI during login.
            remove_old_wallpapers(new_image_path)
            return UpdateResult(True, f"Wallpaper updated: {item.title}", item)

        except (ApodApiError, DownloadError, WallpaperError, OSError, RuntimeError) as exc:
            log.exception("APOD update failed")
            if restored:
                return UpdateResult(
                    True,
                    f"Using your last saved APOD (offline or NASA unavailable). {exc}",
                )
            return UpdateResult(False, str(exc))
