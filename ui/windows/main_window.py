from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget
)
from PyQt6.QtCore import Qt

from ui.pages.halls_page import HallsPage
from ui.pages.accounts_page import AccountsPage
from ui.pages.guests_page import GuestsPage
from ui.pages.reports_page import ReportsPage
from ui.pages.tariffs_page import TariffsPage
from ui.pages.history_page import HistoryPage
from services.permission import has_permission


class MainWindow(QMainWindow):
    def __init__(self, employee):
        super().__init__()

        self.employee = employee
        self.setWindowTitle("Информационная система управления компьютерным клубом")
        self.setMinimumSize(860, 580)
        area = self.screen().availableGeometry()
        self.resize(min(1180, int(area.width() * 0.88)), min(760, int(area.height() * 0.85)))
        self.move(area.center() - self.rect().center())

        self.setStyleSheet("""
            QMainWindow {
                background-color: #151d2b;
            }

            QWidget {
                color: #e8edf7;
                font-family: "Segoe UI";
                border: none;
            }

            QLabel {
                border: none;
                background: transparent;
            }

            QWidget#corner {
                background-color: #192536;
                border-right: 1px solid #2b3b52;
                border-bottom: 1px solid #2b3b52;
            }

            QWidget#header {
                background-color: #1c293a;
                border-bottom: 1px solid #2b3b52;
            }

            QWidget#sidebar {
                background-color: #192536;
                border-right: 1px solid #2b3b52;
            }

            QPushButton#menu_button {
                background: transparent;
                color: #aab8ca;
                border-radius: 9px;
                padding: 13px 15px;
                text-align: left;
                font-size: 14px;
                font-weight: 500;
            }

            QPushButton#menu_button:hover {
                background-color: #293b53;
                color: white;
            }

            QPushButton#menu_button:checked {
                background-color: #286fd1;
                color: white;
                font-weight: 600;
            }

            QLabel#employee_name {
                font-size: 14px;
                font-weight: 600;
                color: #dce6f3;
            }
        """)

        self.create_interface()

    def create_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(0)

        corner = QWidget()
        corner.setObjectName("corner")
        corner.setFixedSize(220, 60)
        top.addWidget(corner)

        top.addWidget(self.create_header(), 1)
        root.addLayout(top)

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)

        content.addWidget(self.create_sidebar())

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("background-color: #151d2b;")
        content.addWidget(self.pages, 1)

        root.addLayout(content)
        self.add_pages()

    def create_header(self):
        header = QWidget()
        header.setObjectName("header")
        header.setFixedHeight(60)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(25, 0, 28, 0)

        roles = {
            "manager": "Управляющий",
            "admin": "Администратор"
        }

        role = roles.get(self.employee["role"], self.employee["role"])
        name = QLabel(f"{self.employee['full_name']}  ·  {role}")
        name.setObjectName("employee_name")

        layout.addWidget(name)
        layout.addStretch()

        return header

    def create_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 18, 12, 18)
        layout.setSpacing(7)

        self.menu_buttons = []

        items = [
            ("Залы", 0, None),
            ("Тарифы", 1, None),
            ("Гости", 2, None),
            ("История", 3, None),
            ("Отчётность", 4, "reports.view"),
            ("Учётные записи", 5, "employees.manage")
        ]

        for title, index, permission in items:
            if permission and not has_permission(self.employee, permission):
                continue

            button = QPushButton(title)
            button.setObjectName("menu_button")
            button.setCheckable(True)
            button.setMinimumHeight(43)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, i=index: self.change_page(i)
            )

            layout.addWidget(button)
            self.menu_buttons.append((button, index))

        layout.addStretch()
        return sidebar

    def add_pages(self):
        self.pages.addWidget(HallsPage(self.employee))

        self.pages.addWidget(TariffsPage(self.employee))
        self.pages.addWidget(GuestsPage(self.employee))
        self.pages.addWidget(HistoryPage())
        if has_permission(self.employee, "reports.view"):
            self.pages.addWidget(ReportsPage())
        if has_permission(self.employee, "employees.manage"):
            self.pages.addWidget(AccountsPage())

        self.change_page(0)

    def change_page(self, index):
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)

            for button, page_index in self.menu_buttons:
                button.setChecked(page_index == index)
