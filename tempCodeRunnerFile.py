import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import Espion


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Espion()
    window.show()
    sys.exit(app.exec())
