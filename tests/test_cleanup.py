from pathlib import Path
import os

from app.core.cleanup import remove_old_wallpapers


def test_cleanup_keeps_current_and_two_previous_apods(tmp_path):
    oldest = tmp_path / "APOD_2026-11-05.jpg"
    previous = tmp_path / "APOD_2026-11-06.jpg"
    newest_previous = tmp_path / "APOD_2026-11-07.jpg"
    current = tmp_path / "APOD_2026-11-08.png"
    unrelated = tmp_path / "holiday.jpg"

    for path in (oldest, previous, newest_previous, current, unrelated):
        path.write_bytes(b"x")

    # Make the mtime ordering deterministic for the cleanup policy.
    for index, path in enumerate((oldest, previous, newest_previous, current)):
        os.utime(path, (100 + index, 100 + index))

    removed = remove_old_wallpapers(current, tmp_path)

    assert oldest in removed
    assert not oldest.exists()
    assert previous.exists()
    assert newest_previous.exists()
    assert current.exists()
    assert unrelated.exists()
