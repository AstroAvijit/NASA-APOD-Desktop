# NASA APOD Desktop

**Bring the universe to your desktop.**

NASA APOD Desktop is an independent desktop application that retrieves NASA's Astronomy Picture of the Day (APOD), displays its image and explanation, and can apply the image as your desktop wallpaper.

## Features

- Retrieves the latest available APOD information.
- Displays the image, title, publication date, image credit and explanation.
- Applies an APOD image as the desktop wallpaper.
- Provides a system-tray menu for showing the application and checking for an update.
- Can launch automatically when the user logs in.
- Restores the last successfully saved APOD from local storage before attempting a network update.
- Retains the saved wallpaper if NASA cannot be reached or a new image cannot be downloaded.
- Prefers NASA's original image asset where the API provides a supported original-asset URL.

## Screenshots

Screenshots will be added in a future update.

## Download and install on Ubuntu

Download the AMD64 `.deb` package from the [GitHub Releases](../../releases) page.

Install the downloaded package from a terminal. For version 0.1.3:

```bash
sudo apt install ./nasa-apod-desktop_0.1.3_amd64.deb
```

Launch **NASA APOD Desktop** from your desktop application menu.

To remove the application:

```bash
sudo apt remove nasa-apod-desktop
```

Removing the application does not intentionally remove the user's downloaded wallpapers or settings.

## Compatibility

- Ubuntu Linux on AMD64 (`x86_64`).
- GNOME desktop environment has been tested by the maintainer. KDE Plasma integration is also implemented but has not been independently verified for this public release.
- Other Linux distributions and desktop environments may behave differently.

## Offline behaviour

The application stores the last successful APOD image locally. At startup, it attempts to restore that image before checking NASA. If the network is unavailable or NASA cannot provide a new image, the application retains the saved image.

An internet connection is required to retrieve new APOD information and images. The application does not currently promise an automatic update immediately when network connectivity returns later in the same day; use **Check for today's APOD** to retry.

## Local data

On Linux, the application stores its data in:

- Wallpapers and logs: `~/.local/share/NASA APOD Desktop/`
- Settings: `~/.config/NASA APOD Desktop/`

## Build from source

See [BUILDING.md](BUILDING.md) for Ubuntu build instructions.

For development and tests:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
pytest
```

## Reporting bugs and suggesting improvements

Please open an issue in this repository. Include your operating system, desktop environment, application version and relevant error messages. Remove personal information from logs before sharing them.

## NASA and trademarks

This is an independent, community-developed application and is not affiliated with, sponsored by, or endorsed by NASA. NASA APOD content remains subject to the rights and usage terms applicable to each image and contribution. The MIT licence in this repository applies to this project's original software code; it does not relicense NASA content or third-party dependencies.

## Licence

The original software code in this repository is made available under the MIT License. See [LICENSE](LICENSE).
