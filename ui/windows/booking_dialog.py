from datetime import datetime, timedelta, timezone
from functools import partial

from psycopg2 import Error
from PyQt6.QtCore import QTime, QTimer
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QLabel, QMessageBox, QPushButton,
    QSpinBox, QTimeEdit, QTabWidget, QVBoxLayout, QWidget,
)

from repositories import club, computers, sessions, tariffs
from ui.dialog_style import DIALOG_STYLE


class BookingDialog(QDialog):
    def __init__(self, parent, computer, employee):
        super().__init__(parent)
        self.pc = computer["id"]
        self.employee = employee["id"]
        self.setWindowTitle("Бронирование и оплата сеанса")
        self.setMinimumWidth(570)
        self.setStyleSheet(DIALOG_STYLE)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(13)
        heading = QLabel(f"ПК № {computer['pc_number']} · {computer['hall_name']}")
        heading.setStyleSheet("font-size: 17px; font-weight: 700;")
        root.addWidget(heading)
        tabs = QTabWidget()
        root.addWidget(tabs)
        booking = QWidget()
        tabs.addTab(booking, "Игра и бронь")
        controls = QWidget()
        tabs.addTab(controls, "Управление ПК")
        actions = QFormLayout(controls)
        status = computer["status"]
        self.can_book = status not in ("blocked", "maintenance")
        self.can_play = status in ("free", "ended") and computer["session_id"] is None
        statuses = {"free": "Свободен", "busy": "Занят", "ended": "Сессия завершена",
                    "blocked": "Заблокирован", "maintenance": "На обслуживании"}
        actions.addRow("Текущий статус", QLabel(statuses[status]))
        self.session_id = computer["session_id"]
        if self.session_id:
            finish = QPushButton("Завершить сеанс")
            finish.clicked.connect(partial(self.submit, "finish"))
            actions.addRow(finish)
        else:
            for value, label in [("free", "Освободить ПК"), ("maintenance", "На обслуживание"),
                                 ("blocked", "Заблокировать")]:
                button = QPushButton(label)
                button.setEnabled(status != value)
                button.clicked.connect(partial(self.submit, value))
                actions.addRow(button)
        if status != "free":
            tabs.setCurrentWidget(controls)
        layout = QFormLayout(booking)
        layout.setVerticalSpacing(9)
        self.guest = QComboBox()
        for guest in club.guests():
            self.guest.addItem(f"{guest['login']} · {guest['money_balance']} ₽", guest["id"])
        self.guest.addItem("Без гостя", None)
        layout.addRow("Гость", self.guest)
        self.method = QComboBox()
        layout.addRow("Оплата при запуске", self.method)
        self.tariff = QComboBox()
        for tariff in tariffs.get_active_tariffs_by_hall(computer["hall_id"]):
            self.tariff.addItem(f"{tariff['name']} · {tariff['price']} ₽", tariff)
        layout.addRow("Тариф", self.tariff)
        self.hours = QSpinBox()
        self.hours.setRange(1, 24)
        layout.addRow("Часов по почасовому тарифу", self.hours)
        now = datetime.now(timezone(timedelta(hours=3)))
        self.time = QTimeEdit(QTime(now.hour, now.minute).addSecs(60))
        self.time.setDisplayFormat("HH:mm")
        layout.addRow("Начало брони сегодня (МСК)", self.time)
        self.total = QLabel()
        layout.addRow("К оплате при запуске", self.total)
        self.tariff.currentIndexChanged.connect(self.update_price)
        self.hours.valueChanged.connect(self.update_price)
        self.update_price()
        self.bookings = QComboBox()
        self.reservations = sessions.reservations_for_pc(self.pc)
        for row in self.reservations:
            self.bookings.addItem(
                f"{row['starts_at']:%H:%M}–{row['ends_at']:%H:%M} · {row['login']} · "
                f"{row['name']} · {row['cost']} ₽", row["id"])
        for title, action in [("Начать игру сейчас", "play"), ("Забронировать", "book")]:
            button = QPushButton(title)
            button.setEnabled(self.can_play and bool(self.tariff.count()))
            button.clicked.connect(partial(self.submit, action))
            layout.addRow(button)
            if action == "book":
                self.book_button = button
        self.guest.currentIndexChanged.connect(self.update_payment)
        self.update_payment()
        layout.addRow("Брони этого ПК", self.bookings)
        if self.bookings.count():
            notice = QLabel("При запуске списывается цена брони. Игра доступна до конца указанного интервала.")
            notice.setWordWrap(True)
            layout.addRow(notice)
        for title, action in [("Начать по брони", "redeem"), ("Отменить бронь", "cancel")]:
            button = QPushButton(title)
            button.setEnabled(bool(self.bookings.count()))
            button.clicked.connect(partial(self.submit, action))
            layout.addRow(button)

            if action == "redeem":
                self.redeem_button = button
        self.bookings.currentIndexChanged.connect(self.update_redeem)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.update_redeem)
        self.clock.start(1000)
        self.update_redeem()
        close = QPushButton("Закрыть")
        close.clicked.connect(self.reject)
        root.addWidget(close)

    def update_redeem(self):
        index = self.bookings.currentIndex()
        now = datetime.now(timezone.utc)
        available = False
        if index >= 0:
            row = self.reservations[index]
            available = row["starts_at"] <= now < row["ends_at"]
        self.redeem_button.setEnabled(self.can_play and available)

    def update_payment(self):
        self.method.clear()
        anonymous = self.guest.currentData() is None
        if anonymous:
            self.method.addItem("Наличные", "cash")
            self.method.addItem("Карта", "card")
        else:
            self.method.addItem("Баланс гостя", "money_balance")
        can_reserve = self.can_book and not anonymous and bool(self.tariff.count())
        self.book_button.setEnabled(can_reserve)
        self.time.setEnabled(can_reserve)

    def update_price(self):
        tariff = self.tariff.currentData()
        hourly = bool(tariff and tariff["tariff_type"] == "hourly")
        self.hours.setEnabled(hourly)
        if tariff:
            self.total.setText(f"{tariff['price'] * (self.hours.value() if hourly else 1):.2f} ₽")

    def submit(self, action):
        try:
            if action == "finish":
                if QMessageBox.question(self, "Завершить сеанс", "Завершить текущую игру?") != QMessageBox.StandardButton.Yes:
                    return
                sessions.finish_session(self.session_id)
            elif action in ("free", "blocked", "maintenance"):
                computers.update_computer_status(self.pc, action)
            elif action == "cancel":
                sessions.cancel_reservation(self.pc, self.bookings.currentData())
            elif action == "redeem":
                sessions.start_session(self.pc, None, started_by=self.employee,
                                       reservation_id=self.bookings.currentData())
            else:
                time = self.time.time().toPyTime().replace(second=0, microsecond=0)
                sessions.start_session(
                    self.pc, self.tariff.currentData()["id"], self.hours.value(),
                    self.guest.currentData(), self.employee,
                    booking_time=time if action == "book" else None, charge=True,
                    payment_method=self.method.currentData())
        except ValueError as exc:
            QMessageBox.warning(self, self.windowTitle(), str(exc))
            return
        except Error:
            QMessageBox.warning(self, self.windowTitle(), "Не удалось сохранить операцию в базе.")
            return
        self.accept()
