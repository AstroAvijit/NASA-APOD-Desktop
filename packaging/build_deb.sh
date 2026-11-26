#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -d dist/nasa-apod-desktop ]]; then
  echo "Run packaging/build_linux.sh first." >&2
  exit 1
fi

VERSION="$(python3 -c 'from app.config import APP_VERSION; print(APP_VERSION)')"
ARCH="$(dpkg --print-architecture)"
PKG="build/deb/nasa-apod-desktop_${VERSION}_${ARCH}"
rm -rf "$PKG"
mkdir -p "$PKG/opt/nasa-apod-desktop" \
         "$PKG/usr/bin" \
         "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/256x256/apps" \
         "$PKG/DEBIAN"

cp -a dist/nasa-apod-desktop/. "$PKG/opt/nasa-apod-desktop/"
cat > "$PKG/usr/bin/nasa-apod-desktop" <<'LAUNCHER'
#!/usr/bin/env sh
exec /opt/nasa-apod-desktop/nasa-apod-desktop "$@"
LAUNCHER
chmod 755 "$PKG/usr/bin/nasa-apod-desktop"
install -m 644 packaging/nasa-apod-desktop.desktop "$PKG/usr/share/applications/nasa-apod-desktop.desktop"
install -m 644 assets/apod-icon.png "$PKG/usr/share/icons/hicolor/256x256/apps/nasa-apod-desktop.png"

cat > "$PKG/DEBIAN/control" <<CONTROL
Package: nasa-apod-desktop
Version: ${VERSION}
Section: science
Priority: optional
Architecture: ${ARCH}
Maintainer: NASA APOD Desktop Project
Depends: libgl1, libegl1, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libdbus-1-3
Description: NASA Astronomy Picture of the Day desktop wallpaper
 A desktop application that displays NASA's Astronomy Picture of the Day,
 its full explanation, and can apply the image as the desktop wallpaper.
CONTROL
mkdir -p build
dpkg-deb --build "$PKG" "build/nasa-apod-desktop_${VERSION}_${ARCH}.deb"
echo "Created build/nasa-apod-desktop_${VERSION}_${ARCH}.deb"
