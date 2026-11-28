from pathlib import Path
from PySide6.QtCore import QSettings

APP_DIR = Path.home() / "RETROCAM"
PHOTO_DIR = APP_DIR / "photos"


class Settings:
    def __init__(self):
        self.store = QSettings("Retrocam", "Retrocam")

    def get(self, key, default=None):
        return self.store.value(key, default)

    def set(self, key, value):
        self.store.setValue(key, value)
