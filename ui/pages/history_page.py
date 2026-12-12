from psycopg2 import Error
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QHeaderView, QLabel, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from repositories.history import get_operation_history


class HistoryPage(QWidget):
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body = QWidget()
        body.setMaximumWidth(960)
        outer.addWidget(body)
        layout = QVBoxLayout(body)
        title = QLabel("История")
        layout.setContentsMargins(22, 18, 22, 18)
        title.setStyleSheet("font-size:24px;font-weight:bold")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["№", "Логин", "Действие", "№ ПК", "Сумма", "Время / Дата"]
        )
        self.table.setStyleSheet(
            "QTableWidget {background: #192536;} "
            "QHeaderView::section {background: #243249; color: white; padding: 6px;}"
        )
        self.table.setMinimumHeight(180)
        self.table.setMaximumHeight(360)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        self.status = QLabel()
        layout.addWidget(self.status)

    def showEvent(self, event):
        super().showEvent(event)
        self.table.setRowCount(0)
        try:
            records = get_operation_history()
        except Error:
            self.status.setText("Не удалось загрузить историю операций.")
            return
        self.status.setText("" if records else "Операций пока нет.")
        self.table.setRowCount(len(records))
        for row, (number, login, action, pc, amount, timestamp) in enumerate(records):
            values = (number, login, action, pc, amount, timestamp.strftime("%H:%M / %d.%m.%Y"))
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem("—" if value is None else str(value)))
