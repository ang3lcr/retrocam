from PySide6.QtCore import QObject, QTimer, Signal


class DelayedCapture(QObject):
    """Emits once after an optional shutter countdown without blocking the UI."""
    ready = Signal()

    def trigger(self, milliseconds=0):
        QTimer.singleShot(milliseconds, self.ready.emit)
