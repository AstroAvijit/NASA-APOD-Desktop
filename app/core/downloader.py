"""Download and validate an APOD image before making it the active file."""
import logging
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image, UnidentifiedImageError

from app.config import REQUEST_TIMEOUT, USER_AGENT
from app.paths import IMAGE_DIR, ensure_directories

log = logging.getLogger(__name__)

class DownloadError(RuntimeError):
    pass

def download_image(url: str, apod_date: str, destination_dir: Path = IMAGE_DIR) -> Path:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise DownloadError("NASA did not provide a valid image URL.")
    ensure_directories()
    destination_dir.mkdir(parents=True, exist_ok=True)
    temporary = destination_dir / f".APOD_{apod_date}.download"
    try:
        with requests.get(url, stream=True, timeout=REQUEST_TIMEOUT,
                          headers={"User-Agent": USER_AGENT}) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and not content_type.startswith("image/"):
                raise DownloadError(f"Expected an image, received {content_type}.")
            with temporary.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 128):
                    if chunk:
                        output.write(chunk)
        # Verify actual file bytes; do not trust only the HTTP content type.
        with Image.open(temporary) as image:
            image.verify()
            image_format = (image.format or "JPEG").lower()
        extension = {"jpeg": ".jpg", "jpg": ".jpg", "png": ".png",
                     "webp": ".webp", "gif": ".gif", "bmp": ".bmp"}.get(image_format)
        if not extension:
            raise DownloadError(f"Unsupported image format: {image_format}")
        final_path = destination_dir / f"APOD_{apod_date}{extension}"
        temporary.replace(final_path)
        log.info("Downloaded and validated image: %s", final_path)
        return final_path
    except (requests.RequestException, OSError, UnidentifiedImageError) as exc:
        raise DownloadError(f"Image download or validation failed: {exc}") from exc
    finally:
        if temporary.exists():
            temporary.unlink(missing_ok=True)
