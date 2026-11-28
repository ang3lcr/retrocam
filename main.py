import sys
from PySide6.QtWidgets import QApplication
from app.application import RetroCamApplication


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("RETROCAM")
    window = RetroCamApplication()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
