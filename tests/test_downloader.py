from app.core.downloader import DownloadError
import pytest

def test_rejects_invalid_url(tmp_path):
    from app.core.downloader import download_image
    with pytest.raises(DownloadError):
        download_image("file:///etc/passwd", "2026-11-08", tmp_path)
