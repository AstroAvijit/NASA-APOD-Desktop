#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -d dist/nasa-apod-desktop ]]; then
  echo "Run packaging/build_linux.sh first." >&2
  exit 1
fi

command -v linuxdeploy >/dev/null || {
  echo "linuxdeploy is required. Download it from https://github.com/linuxdeploy/linuxdeploy/releases"
  exit 1
}
command -v appimagetool >/dev/null || {
  echo "appimagetool is required. Download it from https://github.com/AppImage/AppImageKit/releases"
  exit 1
}

APPDIR="$ROOT/build/NASA-APOD-Desktop.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a dist/nasa-apod-desktop/. "$APPDIR/usr/bin/"
cp assets/apod-icon.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/nasa-apod-desktop.png"
cp packaging/nasa-apod-desktop.desktop "$APPDIR/nasa-apod-desktop.desktop"
cp assets/apod-icon.png "$APPDIR/nasa-apod-desktop.png"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/usr/bin/env sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/nasa-apod-desktop" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

VERSION="$(python3 -c 'from app.config import APP_VERSION; print(APP_VERSION)')"
ARCH="$(uname -m)"
ARCH=x86_64
APPIMAGE_EXTRACT_AND_RUN=1 appimagetool "$APPDIR" "build/NASA-APOD-Desktop-${VERSION}-${ARCH}.AppImage"
echo "AppImage created in build/"
