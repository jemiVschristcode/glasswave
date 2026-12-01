import sys

from PySide6.QtWidgets import QApplication

from .database import LibraryDatabase
from .window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Glasswave")
    app.setOrganizationName("Glasswave")
    database = LibraryDatabase()
    window = MainWindow(database)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
