from PyQt6.QtWidgets import (
    QDialog, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QMessageBox
)
from PyQt6.QtCore import Qt

from repositories.computers import get_all_computers, get_computer_by_id
from psycopg2 import Error
from ui.dialog_style import DIALOG_STYLE
from ui.windows.booking_dialog import BookingDialog


STATUS_COLORS = {
    "free": "#16a66a",
    "busy": "#e58b27",
    "ended": "#68788d",
    "blocked": "#df4658",
    "maintenance": "#8765d5"
}

STATUS_NAMES = {
    "free": "Свободен",
    "busy": "Занят",
    "ended": "Сессия завершена",
    "blocked": "Заблокирован",
    "maintenance": "На обслуживании"
}


class HallsPage(QWidget):
    def __init__(self, employee):
        super().__init__()
        self.employee = employee

        self.setStyleSheet("""
            QWidget {
                background-color: #151d2b;
                color: #e8edf7;
                font-family: "Segoe UI";
            }

            QLabel {
                border: none;
                background: transparent;
            }

            QWidget#hall_card {
                background-color: #202c3e;
                border: 1px solid #2c3b51;
                border-radius: 16px;
            }

            QLabel#section_title {
                font-size: 21px;
                font-weight: 700;
                color: #f1f5fc;
            }

            QLabel#section_description {
                font-size: 12px;
                color: #8d9bb0;
            }

            QPushButton#computer {
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 16px;
                font-weight: 700;
            }

            QPushButton#help {
                background-color: #263a56;
                color: #65a8ff;
                border: 1px solid #3c5d85;
                border-radius: 18px;
                font-size: 18px;
                font-weight: 700;
                min-width: 36px;
                max-width: 36px;
                min-height: 36px;
                max-height: 36px;
            }

            QPushButton#help:hover {
                background-color: #34547c;
                color: white;
            }
        """)

        self.create_interface()
        self.load_computers()

    def create_interface(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(35, 28, 35, 30)
        main.setSpacing(24)

        header = QHBoxLayout()
        header.addStretch()

        help_button = QPushButton("?")
        help_button.setObjectName("help")
        help_button.setCursor(Qt.CursorShape.PointingHandCursor)
        help_button.clicked.connect(self.show_status_legend)

        header.addWidget(help_button)
        main.addLayout(header)

        halls = QHBoxLayout()
        halls.setSpacing(22)

        self.basic_grid = self.create_hall_card(
            halls, "Basic", "Стандартный зал", 1
        )

        vip_card = QWidget()
        vip_card.setObjectName("hall_card")

        vip_layout = QVBoxLayout(vip_card)
        vip_layout.setContentsMargins(22, 20, 22, 22)
        vip_layout.setSpacing(18)

        self.vip_grid = self.add_hall_section(
            vip_layout, "VIP", "Зал повышенного комфорта"
        )

        vip_layout.addSpacing(12)

        self.vip_plus_grid = self.add_hall_section(
            vip_layout, "VIP+", "Премиальный зал"
        )

        vip_layout.addStretch()
        halls.addWidget(vip_card, 2)

        main.addLayout(halls)
        main.addStretch()

    def add_hall_section(self, layout, name, description):
        title = QLabel(name)
        title.setObjectName("section_title")

        subtitle = QLabel(description)
        subtitle.setObjectName("section_description")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(12)
        layout.addLayout(grid)

        return grid

    def create_hall_card(self, parent, name, description, stretch):
        card = QWidget()
        card.setObjectName("hall_card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(18)

        grid = self.add_hall_section(layout, name, description)
        layout.addStretch()

        parent.addWidget(card, stretch)
        return grid

    def load_computers(self):
        try:
            computers = get_all_computers()
            for grid in (self.basic_grid, self.vip_grid, self.vip_plus_grid):
                while grid.count():
                    grid.takeAt(0).widget().deleteLater()
            for computer in computers:
                self.add_computer_button(computer)

        except Exception as error:
            QMessageBox.critical(
                self, "Ошибка",
                f"Не удалось загрузить компьютеры:\n{error}"
            )

    def add_computer_button(self, computer):
        number = computer["pc_number"]
        hall = computer["hall_name"]
        status = computer["status"]

        button = QPushButton(str(number))
        button.setObjectName("computer")
        button.setFixedSize(62, 62)
        button.setCursor(Qt.CursorShape.PointingHandCursor)

        color = STATUS_COLORS.get(status, "#526477")
        button.setStyleSheet(f"""
            QPushButton#computer {{
                background-color: {color};
            }}
            QPushButton#computer:hover {{
                background-color: {color};
                border: 2px solid white;
            }}
        """)

        status_name = STATUS_NAMES.get(status, "Неизвестный статус")
        button.setToolTip(
            f"Компьютер № {number}\n"
            f"Зал: {hall}\n"
            f"Статус: {status_name}"
        )

        button.clicked.connect(
            lambda checked=False, item=computer: self.open_computer(item)
        )

        grids = {
            "Basic": (self.basic_grid, (number - 1) % 5, (number - 1) // 5),
            "VIP": (self.vip_grid, (number - 11) // 5, (number - 11) % 5),
            "VIP+": (self.vip_plus_grid, (number - 17) // 5, (number - 17) % 5)
        }

        if hall in grids:
            grid, row, column = grids[hall]
            if hall == "VIP" and number == 16:
                column = 4
            grid.addWidget(button, row, column)

    def open_computer(self, computer):
        try:
            computer = get_computer_by_id(computer["id"])
            if computer is None:
                self.load_computers()
                return
            dialog = BookingDialog(self, computer, self.employee)
            dialog.exec()
            self.load_computers()
        except Error:
            QMessageBox.warning(self, "Бронирование", "Не удалось загрузить данные бронирования.")

    def show_status_legend(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Обозначения статусов")
        dialog.setFixedWidth(340)

        dialog.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(13)

        title = QLabel("Обозначения статусов")
        title.setStyleSheet("font-size: 17px; font-weight: 700;")
        layout.addWidget(title)

        for status, color in STATUS_COLORS.items():
            row = QHBoxLayout()

            indicator = QLabel("●")
            indicator.setStyleSheet(f"color: {color}; font-size: 19px;")

            row.addWidget(indicator)
            row.addWidget(QLabel(STATUS_NAMES[status]))
            row.addStretch()

            layout.addLayout(row)

        close_button = QPushButton("Закрыть")
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)

        dialog.exec()
