# Building NASA APOD Desktop

This public release targets Ubuntu Linux on AMD64 (`x86_64`). The GitHub Actions workflow builds the Linux `.deb` package. Windows packaging is not part of this release.

## Ubuntu: build the `.deb`

On Ubuntu, install the system build dependencies:

```bash
sudo apt update
sudo apt install -y dpkg-dev libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 \
  libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 \
  libxcb-xinerama0 libxcb-xkb1 libdbus-1-3
```

Then, from the project root:

```bash
bash packaging/build_linux.sh
bash packaging/build_deb.sh
```

The package is created in `build/`. Install it with:

```bash
sudo apt install ./build/nasa-apod-desktop_0.1.3_amd64.deb
```

The package version is read from `app/config.py`. When preparing a new release, update `APP_VERSION` there before building.

To remove the installed application:

```bash
sudo apt remove nasa-apod-desktop
```

User settings and downloaded wallpapers are stored outside the installation directory and are not intentionally removed by this command.

## AppImage (optional)

The AppImage helper is separate from the `.deb` build. It requires `linuxdeploy` and `appimagetool` on `PATH`:

```bash
bash packaging/build_linux.sh
bash packaging/build_appimage.sh
```

Test the resulting AppImage on target distributions before publishing it.

## GitHub Actions

The workflow supports manual runs (`workflow_dispatch`) and version tags matching `v*`. To build a tagged release:

```bash
git tag v0.1.3
git push origin v0.1.3
```

The workflow builds and uploads the Ubuntu `.deb` as a GitHub Actions artifact. It does not automatically publish a GitHub Release; attach the tested `.deb` package and its checksum to a release manually.

## Tests

Install development dependencies and run:

```bash
python -m pip install -r requirements-dev.txt
pytest
```
