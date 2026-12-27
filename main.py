import logging
import sys

from PySide6 import QtWidgets
from PySide6.QtCore import Qt

from app.main_window import MainWindow
from app.port_checker import trigger_firewall_prompt
from config.logging_config import setup_logging
from resources.resources import qInitResources


if __name__ == "__main__":
    setup_logging()
    qInitResources()

    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    trigger_firewall_prompt()

    window = MainWindow()
    window.show()

    logging.info("Application started.")
    sys.exit(app.exec())
