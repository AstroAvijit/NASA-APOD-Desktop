"""NASA APOD feed client. Handles object or list-shaped API responses."""
import logging
from datetime import date as date_type
from urllib.parse import urlparse
import requests

from app.config import APOD_ENDPOINT, REQUEST_TIMEOUT, USER_AGENT
from app.core.models import ApodItem

log = logging.getLogger(__name__)

class ApodApiError(RuntimeError):
    pass

def _first_nonempty(data: dict, *keys):
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None
    
def _get_original_asset_url(image_url: str) -> str | None:
    """Resolve NASA's dynamic-image URL to its original DAM asset URL."""
    parsed = urlparse(image_url)

    if parsed.hostname != "assets.science.nasa.gov":
        return None

    prefix = "/dynamicimage/assets/"

    if not parsed.path.startswith(prefix):
        return None

    original_path = "/content/dam/" + parsed.path[len(prefix):]

    return parsed._replace(
        path=original_path,
        query="",
        fragment=""
    ).geturl()

def _normalise_payload(payload, requested_date: str | None = None) -> ApodItem:
    # WordPress collection endpoints may return a one-item list.
    if isinstance(payload, list):
        if not payload:
            raise ApodApiError("NASA returned no APOD entry for this date.")
        payload = payload[0]
    if not isinstance(payload, dict):
        raise ApodApiError("Unexpected response format from NASA.")

    # Some WordPress APIs place custom fields inside acf/meta.
    merged = dict(payload)
    for container_key in ("acf", "meta", "fields"):
        nested = payload.get(container_key)
        if isinstance(nested, dict):
            for key, value in nested.items():
                merged.setdefault(key, value)

    item_date = _first_nonempty(merged, "date", "apod_date", "post_date") or requested_date
    title_value = merged.get("title", "")
    if isinstance(title_value, dict):
        title_value = title_value.get("rendered", "")
    title = title_value.strip() if isinstance(title_value, str) else ""
    if not title:
        title = _first_nonempty(merged, "headline", "name") or "NASA Astronomy Picture of the Day"

    explanation_value = _first_nonempty(
        merged, "explanation", "description", "content_text"
    ) or ""
    if not explanation_value and isinstance(merged.get("content"), dict):
        content_rendered = merged["content"].get("rendered")
        if isinstance(content_rendered, str):
            explanation_value = content_rendered
    if not item_date:
        item_date = date_type.today().isoformat()

    media_type = (_first_nonempty(merged, "media_type", "type") or "image").lower()
    hdurl = _first_nonempty(merged, "hdurl")
    image_url = hdurl or _first_nonempty(merged, "image_url", "image", "url")

    # Prefer NASA's original asset over its dynamically compressed rendition.
    if hdurl:
        original_url = _get_original_asset_url(hdurl)
        if original_url:
            image_url = original_url
            log.info("Using original NASA APOD asset: %s", image_url)
    # Avoid treating the APOD article permalink as an image URL.
    if image_url:
        parsed = urlparse(image_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            image_url = None
        elif "science.nasa.gov" in parsed.netloc and "/image-article/" in parsed.path:
            image_url = _first_nonempty(merged, "hdurl", "image_url", "image")
    page_url = _first_nonempty(merged, "permalink", "link", "page_url")
    copyright = _first_nonempty(merged, "copyright", "credit")
    return ApodItem(item_date, title, explanation_value, media_type, image_url, page_url, copyright)

class ApodApiClient:
    def __init__(self, session=None):
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def fetch(self, requested_date: str | None = None) -> ApodItem:
        params = {"date": requested_date} if requested_date else {}
        try:
            response = self.session.get(APOD_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ApodApiError(f"Could not retrieve APOD data: {exc}") from exc
        item = _normalise_payload(payload, requested_date)
        log.info("Retrieved APOD metadata for %s: %s", item.date, item.title)
        return item
