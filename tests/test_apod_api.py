from app.core.apod_api import _normalise_payload

def test_normalise_legacy_style_payload():
    item = _normalise_payload({
        "date": "2026-11-08",
        "title": "A nebula",
        "explanation": "A beautiful nebula.",
        "media_type": "image",
        "hdurl": "https://example.org/image.jpg",
        "url": "https://example.org/image.jpg",
    })
    assert item.date == "2026-11-08"
    assert item.title == "A nebula"
    assert item.image_url == "https://example.org/image.jpg"

def test_normalise_video():
    item = _normalise_payload({
        "date": "2026-11-08", "title": "Video",
        "media_type": "video", "url": "https://youtube.com/example"
    })
    assert item.media_type == "video"
