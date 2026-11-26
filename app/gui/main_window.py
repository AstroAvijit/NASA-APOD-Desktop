"""Main PySide6 window for NASA APOD Desktop."""
import html
import json
import logging
import re
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, QTimer
from PySide6.QtGui import QAction, QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout,
    QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QSizePolicy,
    QSystemTrayIcon, QTextBrowser, QVBoxLayout, QWidget, QStyle
)

from app.core.startup import is_launch_at_login_enabled, set_launch_at_login
from app.gui.workers import UpdateWorker
from app.paths import SETTINGS_FILE

log = logging.getLogger(__name__)

def _explanation_html(explanation: str) -> str:
    """Render the complete official explanation, retaining NASA HTML when present."""
    text = (explanation or "").strip()
    if not text:
        body = "<p>No explanation was supplied by NASA for this entry.</p>"
    elif re.search(r"</?[a-z][^>]*>", text, flags=re.IGNORECASE):
        body = text
    else:
        body = "\n".join(
            f"<p>{html.escape(part).replace(chr(10), '<br>')}</p>"
            for part in re.split(r"\n\s*\n", text) if part.strip()
        )
    return (
        "<html><head><style>"
        "body { font-family: 'Noto Sans', 'Segoe UI', sans-serif; "
        "font-size: 14px; line-height: 1.65; color: #dce5f2; }"
        "p { margin: 0 0 13px 0; } a { color: #79b8ff; }"
        "strong, b { color: #ffffff; }"
        "</style></head><body>" + body + "</body></html>"
    )

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(390)
        layout = QVBoxLayout(self)
        heading = QLabel("Application settings")
        heading.setObjectName("dialogHeading")
        layout.addWidget(heading)
        self.startup_checkbox = QCheckBox("Launch NASA APOD Desktop when I log in")
        self.startup_checkbox.setChecked(is_launch_at_login_enabled())
        layout.addWidget(self.startup_checkbox)
        note = QLabel(
            "When enabled, the application starts in the system tray and checks "
            "for the latest APOD."
        )
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self):
        try:
            set_launch_at_login(self.startup_checkbox.isChecked())
        except (OSError, ImportError) as exc:
            QMessageBox.warning(self, "Settings not saved", str(exc))
            return
        self.accept()

class MainWindow(QMainWindow):
    def __init__(self, start_minimized=False):
        super().__init__()
        self.setWindowTitle("NASA APOD Desktop")
        self.setMinimumSize(780, 720)
        self.resize(1040, 900)
        self.worker = None
        self.current_pixmap = None
        self.current_item = None
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        self._allow_quit = False
        self._build_ui()
        self._build_tray()
        self._apply_style()
        if start_minimized and self.tray_available:
            self.hide()
        else:
            self.show()
        # Wait until GNOME has finished restoring the desktop session, then
        # restore the cached APOD locally and check NASA only if the system date
        # has not already been checked successfully.
        QTimer.singleShot(6000, self._startup_update)

    def _build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        app_title = QLabel("NASA APOD")
        app_title.setObjectName("appTitle")
        subtitle = QLabel("Astronomy Picture of the Day")
        subtitle.setObjectName("muted")
        brand.addWidget(app_title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        settings = QPushButton("Settings")
        settings.setObjectName("secondaryButton")
        settings.clicked.connect(self.open_settings)
        header.addWidget(settings)
        root.addLayout(header)

        self.status_label = QLabel("Checking NASA for today's picture…")
        self.status_label.setObjectName("statusLabel")
        root.addWidget(self.status_label)

        image_frame = QFrame()
        image_frame.setObjectName("imageCard")
        image_layout = QVBoxLayout(image_frame)
        image_layout.setContentsMargins(12, 12, 12, 12)
        self.image_label = QLabel("Your APOD image will appear here")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumHeight(250)
        self.image_label.setMaximumHeight(420)
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_label.setObjectName("apodImage")
        image_layout.addWidget(self.image_label)
        root.addWidget(image_frame)

        self.title_label = QLabel("Astronomy Picture of the Day")
        self.title_label.setObjectName("apodTitle")
        self.title_label.setWordWrap(True)
        root.addWidget(self.title_label)

        self.meta_label = QLabel("Waiting for APOD metadata")
        self.meta_label.setObjectName("muted")
        root.addWidget(self.meta_label)

        self.credit_label = QLabel("")
        self.credit_label.setObjectName("creditLabel")
        self.credit_label.setWordWrap(True)
        root.addWidget(self.credit_label)

        section = QLabel("NASA's official explanation")
        section.setObjectName("sectionHeading")
        root.addWidget(section)

        self.description = QTextBrowser()
        self.description.setObjectName("descriptionBrowser")
        self.description.setOpenExternalLinks(True)
        self.description.setReadOnly(True)
        self.description.setMinimumHeight(250)
        self.description.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.description.setHtml("<p>The complete APOD explanation will appear here.</p>")
        root.addWidget(self.description, 1)

        controls = QHBoxLayout()
        self.update_button = QPushButton("Check for today's APOD")
        self.update_button.setObjectName("primaryButton")
        self.update_button.clicked.connect(lambda: self.start_update(False))
        self.apply_button = QPushButton("Apply wallpaper")
        self.apply_button.setObjectName("secondaryButton")
        self.apply_button.clicked.connect(lambda: self.start_update(True))
        self.nasa_button = QPushButton("Open NASA page")
        self.nasa_button.setObjectName("secondaryButton")
        self.nasa_button.setEnabled(False)
        self.nasa_button.clicked.connect(self.open_nasa_page)
        controls.addWidget(self.update_button)
        controls.addWidget(self.apply_button)
        controls.addStretch()
        controls.addWidget(self.nasa_button)
        root.addLayout(controls)

        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")

    def _build_tray(self):
        if not self.tray_available:
            self.tray = None
            return
        self.tray = QSystemTrayIcon(self)
        icon = QApplication.style().standardIcon(
            QStyle.StandardPixmap.SP_DesktopIcon
        )
        self.tray.setIcon(icon)
        self.tray.setToolTip("NASA APOD Desktop")
        menu = QMenu()
        show_action = QAction("Show NASA APOD Desktop", self)
        show_action.triggered.connect(self.show_window)
        update_action = QAction("Check for today's APOD", self)
        update_action.triggered.connect(lambda: self.start_update(False))
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_application)
        menu.addAction(show_action)
        menu.addAction(update_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #101722; color: #e7edf5;
                font-family: "Noto Sans", "Segoe UI", sans-serif; font-size: 13px;
            }
            QLabel#appTitle { color: #f4f7fb; font-size: 25px; font-weight: 700; }
            QLabel#apodTitle { color: #f4f7fb; font-size: 23px; font-weight: 650; }
            QLabel#sectionHeading { color: #f4f7fb; font-size: 16px; font-weight: 650; }
            QLabel#muted, QLabel#creditLabel { color: #9eacbd; }
            QLabel#statusLabel {
                color: #a9c9ef; background: #18283a; border: 1px solid #263d57;
                border-radius: 8px; padding: 9px 12px;
            }
            QFrame#imageCard {
                background: #172231; border: 1px solid #29394c; border-radius: 13px;
            }
            QLabel#apodImage { color: #91a2b6; background: #0b111a; border-radius: 8px; }
            QTextBrowser#descriptionBrowser {
                background: #172231; color: #dce5f2; border: 1px solid #29394c;
                border-radius: 10px; padding: 12px; selection-background-color: #315b85;
            }
            QPushButton { border-radius: 8px; padding: 10px 16px; font-weight: 600; }
            QPushButton#primaryButton { background: #2878c7; color: white; border: 1px solid #3989d8; }
            QPushButton#primaryButton:hover { background: #3488d8; }
            QPushButton#secondaryButton { background: #202d3d; color: #e7edf5; border: 1px solid #35485e; }
            QPushButton#secondaryButton:hover { background: #2a3b50; }
            QPushButton:disabled { color: #718096; }
            QStatusBar { color: #91a2b6; }
            QMenu { background: #172231; color: #e7edf5; border: 1px solid #35485e; }
            QMenu::item:selected { background: #2878c7; }
            QLabel#dialogHeading { font-size: 18px; font-weight: 700; color: #f4f7fb; }
        """)

    def _startup_update(self):
        # update_wallpaper() restores the cached image before its date check or
        # any network request. No repeated timers or network polling are needed.
        self.start_update(force=False)

    def _restore_cached_wallpaper(self):
        from app.gui.workers import RestoreWorker
        if getattr(self, "restore_worker", None) is not None and self.restore_worker.isRunning():
            return
        self.restore_worker = RestoreWorker(parent=self)
        self.restore_worker.completed.connect(self._restore_finished)
        self.restore_worker.start()

    def _restore_finished(self, restored, message):
        if restored:
            self._load_saved_image()
            log.info("Startup cached wallpaper check: %s", message)
        elif message:
            log.warning("Startup cached wallpaper check: %s", message)

    def start_update(self, force=False):
        if self.worker is not None and self.worker.isRunning():
            return
        self.update_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.status_label.setText("Contacting NASA and checking your wallpaper…")
        self.statusBar().showMessage("Updating APOD…")
        self.worker = UpdateWorker(force=force, parent=self)
        self.worker.completed.connect(self._update_finished)
        self.worker.finished.connect(self._worker_stopped)
        self.worker.start()

    def _worker_stopped(self):
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        self.update_button.setEnabled(True)
        self.apply_button.setEnabled(True)

    def _update_finished(self, result):
        if result.item is not None:
            self.current_item = result.item
            self._show_item(result.item)
        if result.success:
            self.status_label.setText(result.message)
            self.statusBar().showMessage(result.message, 8000)
            self._load_saved_image()
        else:
            self.status_label.setText(f"Update failed: {result.message}")
            self.statusBar().showMessage("APOD update failed", 8000)
            if result.item is None:
                self.description.setHtml(
                    "<p>NASA's APOD information could not be retrieved. "
                    "Please check your internet connection and try again.</p>"
                )
        if self.tray:
            self.tray.setToolTip(f"NASA APOD Desktop — {result.message}")

    def _show_item(self, item):
        self.title_label.setText(item.title)
        self.meta_label.setText(f"{item.date}  •  NASA Astronomy Picture of the Day")
        self.description.setHtml(_explanation_html(item.explanation))
        self.nasa_button.setEnabled(bool(item.page_url))
        self.credit_label.setText(f"Image credit: {item.copyright}" if item.copyright else "")
        if item.media_type != "image":
            self.current_pixmap = None
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText(f"Today's APOD is a {item.media_type}, not a still image.")

    def _load_saved_image(self):
        try:
            settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            image_path = Path(settings.get("last_image_path", ""))
        except (OSError, ValueError, TypeError):
            return
        if not image_path.is_file():
            return
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            return
        self.current_pixmap = pixmap
        self._display_scaled_image()

    def _display_scaled_image(self):
        if self.current_pixmap is None:
            return
        self.image_label.setPixmap(self.current_pixmap.scaled(
            self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        ))
        self.image_label.setText("")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._display_scaled_image()

    def open_nasa_page(self):
        if self.current_item and self.current_item.page_url:
            QDesktopServices.openUrl(QUrl(self.current_item.page_url))

    def open_settings(self):
        SettingsDialog(self).exec()

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    def quit_application(self):
        self._allow_quit = True
        if self.tray:
            self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if self.tray_available and not self._allow_quit:
            self.hide()
            self.statusBar().showMessage("NASA APOD Desktop is still running in the system tray.")
            event.ignore()
        else:
            event.accept()
