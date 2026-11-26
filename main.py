"""NASA APOD Desktop entry point."""
import argparse
import sys
from app.logger import configure_logging
from app.core.update_manager import UpdateManager

def main():
    parser = argparse.ArgumentParser(description="NASA APOD Desktop")
    parser.add_argument("--update-now", action="store_true",
                        help="Fetch today's APOD and apply it as wallpaper, then exit")
    parser.add_argument("--minimized", action="store_true",
                        help="Start minimized to the system tray")
    args = parser.parse_args()
    configure_logging()

    if args.update_now:
        result = UpdateManager().update_wallpaper()
        print(result.message)
        return 0 if result.success else 1

    from PySide6.QtWidgets import QApplication, QSystemTrayIcon
    from app.gui.main_window import MainWindow
    app = QApplication(sys.argv[:1])
    app.setApplicationName("NASA APOD Desktop")
    app.setOrganizationName("NASA APOD Desktop")
    if QSystemTrayIcon.isSystemTrayAvailable():
        app.setQuitOnLastWindowClosed(False)
    window = MainWindow(start_minimized=args.minimized)
    if not args.minimized or not QSystemTrayIcon.isSystemTrayAvailable():
        window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
