"""Application defaults and stable identifiers."""
APP_NAME = "NASA APOD Desktop"
APP_VERSION = "0.1.3"
APOD_ENDPOINT = "https://science.nasa.gov/wp-json/wp/v2/apod-basic"
REQUEST_TIMEOUT = (10, 45)  # connect, read seconds
USER_AGENT = f"{APP_NAME}/{APP_VERSION} (desktop wallpaper client)"
