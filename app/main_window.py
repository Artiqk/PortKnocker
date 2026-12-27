import logging
import threading
from typing import Dict, List, Optional

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt

from app.network_utils import get_local_ips
from app.port_checker import CheckError, check_ports
from app.port_input import MAX_PORTS, Port, parse_ports

OPEN = ('#00695F', '#FFFFFF')
CLOSED = ('#F6D9CE', '#7A2A10')
TESTING = ('#CFEDEA', '#00504A')
NEUTRAL = ('#E6EEEE', '#14282B')

# status: (label, detail, (background, text color))
STATUSES = {
    'ready': ("Ready", "", NEUTRAL),
    'testing': ("Testing", "", TESTING),
    'open': ("Open", "Reachable from the internet", OPEN),
    'refused': ("Closed", "Connection refused", CLOSED),
    'no_response': ("Closed", "No reply: check router and firewall", CLOSED),
    'in_use': ("Not tested", "Used by another program", NEUTRAL),
    'denied': ("Not tested", "Permission denied by the system", NEUTRAL),
    'unavailable': ("Not tested", "Cannot listen on this port", NEUTRAL),
    'error': ("Not tested", "", NEUTRAL),
}

STYLE = """
* { font-family: "JetBrains Mono", "Consolas", "Menlo", "DejaVu Sans Mono", monospace; font-size: 14px; color: #14282B; }
QMainWindow, QWidget#central { background: #F4F8F8; }
QLabel[small="true"] { font-size: 12px; color: #4A6064; }
QLineEdit, QComboBox { min-height: 42px; padding: 0 10px; background: #FFFFFF; border: 1px solid #7F9699; border-radius: 4px; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView { background: #FFFFFF; selection-background-color: #CFEDEA; selection-color: #14282B; }
QPushButton { min-height: 42px; padding: 0 18px; background: transparent; border: 1px solid #7F9699; border-radius: 4px; }
QPushButton:hover { background: #CFDFDF; }
QPushButton#add { background: #DCE8E8; }
QPushButton#start { min-width: 160px; font-weight: 700; color: #FFFFFF; background: #8A3014; border-color: #8A3014; }
QPushButton#start:hover { background: #6F250E; }
QPushButton#remove { min-height: 0; padding: 0; border-color: transparent; color: #4A6064; }
QLineEdit:focus, QComboBox:focus, QPushButton:focus, QPushButton#remove:focus { border: 2px solid #00695F; }
QPushButton#start:focus { border: 2px solid #14282B; }
QLineEdit:disabled, QComboBox:disabled, QPushButton:disabled { color: #4A6064; background: #E6EEEE; }
QPushButton#start:disabled { color: #14282B; background: #C3D3D4; border-color: #C3D3D4; }
QPushButton#remove:disabled { background: transparent; }
QTableWidget { background: #FFFFFF; border: 1px solid #C3D3D4; border-radius: 4px; }
QTableWidget::item { padding: 0 14px; border-bottom: 1px solid #E6EEEE; }
QHeaderView, QHeaderView::section { background: #FFFFFF; font-size: 12px; color: #4A6064; }
QHeaderView::section { padding: 10px 14px; border: none; border-bottom: 1px solid #C3D3D4; }
"""


class ComboBox(QtWidgets.QComboBox):
    """Draws its own arrow, because Qt drops the native one when the stylesheet restyles the box."""

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor('#4A6064'), 1.6))
        x, y = self.width() - 16, self.height() / 2
        painter.drawPolyline([QtCore.QPointF(x - 4, y - 2), QtCore.QPointF(x, y + 2), QtCore.QPointF(x + 4, y - 2)])


class MainWindow(QtWidgets.QMainWindow):
    # Emitted from the test thread, handled in the UI thread.
    finished = QtCore.Signal(object, object)
    failed = QtCore.Signal(str)

    def __init__(self) -> None:
        super().__init__()

        self.ports: List[Port] = []
        self.statuses: Dict[Port, str] = {}
        self.public_ip: Optional[str] = None
        self.busy = False

        self.setWindowIcon(QtGui.QIcon(":icon.ico"))
        self.setWindowTitle("Port Knocker")
        self.setStyleSheet(STYLE)
        self.setMinimumSize(640, 480)
        self.resize(720, 640)
        self.build_ui()

        self.finished.connect(self.show_results)
        self.failed.connect(self.show_failure)

        self.fill_local_ips()
        self.reset_results()
        self.port_input.setFocus()

    def build_ui(self) -> None:
        self.local_ip = ComboBox()
        self.port_input = QtWidgets.QLineEdit()
        self.port_input.setPlaceholderText("8080 or 8000-8010")
        self.port_input.returnPressed.connect(self.add_ports)
        self.protocol = ComboBox()
        self.protocol.addItems(["TCP", "UDP"])
        self.add_button = QtWidgets.QPushButton("Add", objectName='add')
        self.add_button.clicked.connect(self.add_ports)

        form = QtWidgets.QGridLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(6)
        for column, (text, field) in enumerate([
            ("Local IP", self.local_ip), ("Port or range", self.port_input), ("Protocol", self.protocol)
        ]):
            label = QtWidgets.QLabel(text)
            label.setProperty('small', True)
            label.setBuddy(field)
            form.addWidget(label, 0, column)
            form.addWidget(field, 1, column)
        form.addWidget(self.add_button, 1, 3)
        form.setColumnMinimumWidth(0, 190)
        form.setColumnMinimumWidth(2, 88)
        form.setColumnStretch(1, 1)

        self.message = QtWidgets.QLabel()
        self.message.setWordWrap(True)
        self.message.setMinimumHeight(44)

        self.table = QtWidgets.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Port", "Protocol", "Result", ""])
        self.table.setEditTriggers(QtWidgets.QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QtWidgets.QTableWidget.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(45)
        self.table.horizontalHeaderItem(0).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for column in (1, 2):
            self.table.horizontalHeaderItem(column).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        header.setMinimumSectionSize(44)
        header.setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Stretch)
        for column, width in ((0, 100), (1, 100), (3, 60)):
            self.table.setColumnWidth(column, width)

        self.count = QtWidgets.QLabel()
        self.count.setProperty('small', True)
        self.clear_button = QtWidgets.QPushButton("Clear all")
        self.clear_button.clicked.connect(self.clear)
        self.start_button = QtWidgets.QPushButton(objectName='start')
        self.start_button.clicked.connect(self.start)
        QtGui.QShortcut(QtGui.QKeySequence("F5"), self).activated.connect(self.start)

        footer = QtWidgets.QHBoxLayout()
        footer.setSpacing(12)
        footer.addWidget(self.count, 1)
        footer.addWidget(self.clear_button)
        footer.addWidget(self.start_button)

        central = QtWidgets.QWidget(objectName='central')
        layout = QtWidgets.QVBoxLayout(central)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        layout.addLayout(form)
        layout.addWidget(self.message)
        layout.addWidget(self.table, 1)
        layout.addLayout(footer)
        self.setCentralWidget(central)

    def fill_local_ips(self) -> None:
        self.local_ip.clear()
        self.local_ip.addItems(get_local_ips())

    def show_message(self, text: str, error: bool = False) -> None:
        background, color = CLOSED if error else NEUTRAL
        self.message.setStyleSheet(f"background: {background}; color: {color}; border-radius: 4px; padding: 10px 14px; font-size: 13px;")
        self.message.setText(text)

    def reset_results(self) -> None:
        self.statuses = {}
        self.start_button.setText("Start (F5)")
        self.show_message("Press Start to test these ports from the internet." if self.ports else "Add the ports to test.")
        self.refresh_table()

    def refresh_table(self) -> None:
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.ports))

        for row, port in enumerate(self.ports):
            protocol, number = port
            number_item = QtWidgets.QTableWidgetItem(str(number))
            number_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            font = self.table.font()
            font.setBold(True)
            number_item.setFont(font)
            self.table.setItem(row, 0, number_item)
            self.table.setItem(row, 1, QtWidgets.QTableWidgetItem(protocol.upper()))
            self.table.setItem(row, 2, QtWidgets.QTableWidgetItem())
            self.table.setItem(row, 3, QtWidgets.QTableWidgetItem())
            self.table.setCellWidget(row, 2, self.status_widget(self.statuses.get(port, 'ready')))

            remove = QtWidgets.QPushButton("✕", objectName='remove')
            remove.setAccessibleName(f"Remove {protocol.upper()} port {number}")
            remove.setEnabled(not self.busy)
            remove.clicked.connect(lambda _=False, port=port: self.remove_port(port))
            self.table.setCellWidget(row, 3, remove)

        self.count.setText(f"{len(self.ports)} of {MAX_PORTS} ports")

    def status_widget(self, status: str) -> QtWidgets.QWidget:
        label, detail, (background, color) = STATUSES.get(status, STATUSES['error'])
        chip = QtWidgets.QLabel(label)
        chip.setStyleSheet(f"background: {background}; color: {color}; border-radius: 3px; padding: 3px 8px; font-size: 13px; font-weight: 700;")
        detail_label = QtWidgets.QLabel(detail)
        detail_label.setProperty('small', True)

        widget = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(chip, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(detail_label, 1)
        return widget

    def add_ports(self) -> None:
        try:
            self.ports += parse_ports(self.port_input.text(), self.protocol.currentText().lower(), self.ports)
        except ValueError as e:
            self.show_message(str(e), error=True)
        else:
            self.port_input.clear()
            self.reset_results()
            self.table.scrollToBottom()
        self.port_input.setFocus()

    def remove_port(self, port: Port) -> None:
        self.ports.remove(port)
        # Results of the other ports stay valid.
        if self.statuses.pop(port, None) and self.statuses:
            self.refresh_table()
            self.show_summary()
        else:
            self.reset_results()
        self.port_input.setFocus()

    def clear(self) -> None:
        self.ports = []
        self.reset_results()
        self.port_input.setFocus()

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        for widget in (self.local_ip, self.port_input, self.protocol, self.add_button, self.clear_button, self.start_button):
            widget.setEnabled(not busy)
        self.start_button.setText("Testing" if busy else "Test again (F5)")
        self.refresh_table()

    def start(self) -> None:
        if self.busy:
            return
        if not self.ports:
            return self.show_message("Add at least one port first.", error=True)
        if not self.local_ip.currentText():
            self.fill_local_ips()
        host = self.local_ip.currentText()
        if not host:
            return self.show_message("No local network found. Connect to a network and try again.", error=True)

        self.statuses = dict.fromkeys(self.ports, 'testing')
        self.show_message("Testing from the internet.")
        self.set_busy(True)
        threading.Thread(target=self.run_check, args=(host, list(self.ports)), daemon=True).start()

    def run_check(self, host: str, ports: List[Port]) -> None:
        try:
            self.finished.emit(*check_ports(host, ports))
        except CheckError as e:
            self.failed.emit(str(e))
        except Exception:
            logging.exception("Port check failed")
            self.failed.emit("Unexpected error. No port was tested.")

    def show_results(self, public_ip: Optional[str], statuses: Dict[Port, str]) -> None:
        self.public_ip = public_ip
        self.statuses = {port: statuses.get(port, 'error') for port in self.ports}
        self.set_busy(False)
        self.show_summary()
        self.port_input.setFocus()

    def show_failure(self, message: str) -> None:
        self.public_ip = None
        self.statuses = dict.fromkeys(self.ports, 'error')
        self.set_busy(False)
        self.show_message(message, error=True)
        self.port_input.setFocus()

    def show_summary(self) -> None:
        labels = [STATUSES.get(status, STATUSES['error'])[0] for status in self.statuses.values()]
        summary = f"{labels.count('Open')} open, {labels.count('Closed')} closed, {labels.count('Not tested')} not tested."
        if self.public_ip:
            summary += f" Public IP: {self.public_ip}"
        self.show_message(summary)
