from datetime import timedelta

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QGridLayout, QGroupBox, QLabel, QVBoxLayout

from repositories import club
from ui.page_widgets import Page


class ReportsPage(Page):
    def __init__(self):
        super().__init__("Отчётность управляющего")
        self.metrics = QVBoxLayout()
        self.metrics.setSpacing(14)
        self.layout_box.addLayout(self.metrics)
        self.layout_box.addStretch()

    def refresh(self):
        while self.metrics.count():
            self.metrics.takeAt(0).widget().deleteLater()
        today = QDate.currentDate()
        revenue, funds, visits = club.report(today.startOfDay().toPyDateTime(),
                                             today.addDays(1).startOfDay().toPyDateTime())
        groups = [
            ("Выручка по категориям", [(r["name"], f"{r['value']:.2f} ₽") for r in revenue]),
            ("Движение средств по клиентам", [("Пополнения за день", f"{funds:.2f} ₽")]),
            ("Сводка по посещаемости", [("Уникальные гости", str(visits["guests"])),
                                       ("Отработанное время по ПК", str(timedelta(seconds=int(visits["seconds"]))))]),
        ]
        for title, values in groups:
            panel = QGroupBox(title)
            layout = QGridLayout(panel)
            layout.setColumnStretch(0, 1)
            for index, (label, value) in enumerate(values):
                layout.addWidget(QLabel(label), index, 0)
                layout.addWidget(QLabel(value), index, 1, Qt.AlignmentFlag.AlignRight)
            self.metrics.addWidget(panel)
