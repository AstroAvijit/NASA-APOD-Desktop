"""Per-user data, configuration and log paths for Linux."""
from pathlib import Path
import os

APP_DIR_NAME = "NASA APOD Desktop"

DATA_ROOT = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
CONFIG_ROOT = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))

DATA_DIR = DATA_ROOT / APP_DIR_NAME
IMAGE_DIR = DATA_DIR / "wallpapers"
CONFIG_DIR = CONFIG_ROOT / APP_DIR_NAME
LOG_DIR = DATA_DIR / "logs"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
LOG_FILE = LOG_DIR / "apod-desktop.log"

def ensure_directories() -> None:
    for directory in (IMAGE_DIR, CONFIG_DIR, LOG_DIR):
        directory.mkdir(parents=True, exist_ok=True)
