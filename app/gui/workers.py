"""Background workers so network and wallpaper operations do not freeze the UI."""
from PySide6.QtCore import QThread, Signal
from app.core.update_manager import UpdateManager

class UpdateWorker(QThread):
    completed = Signal(object)
    def __init__(self, force: bool = False, parent=None):
        super().__init__(parent)
        self.force = force
    def run(self):
        self.completed.emit(UpdateManager().update_wallpaper(force=self.force))

class RestoreWorker(QThread):
    """Restore the cached wallpaper without making any network requests."""
    completed = Signal(bool, str)
    def run(self):
        manager = UpdateManager()
        try:
            restored = manager.restore_saved_wallpaper()
            self.completed.emit(restored, "Cached APOD wallpaper is active." if restored
                                else "No cached APOD image is available.")
        except Exception as exc:
            self.completed.emit(False, str(exc))
