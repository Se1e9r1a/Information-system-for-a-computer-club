from decimal import Decimal
from functools import partial

from PyQt6.QtWidgets import QComboBox, QMessageBox, QPushButton

from repositories import club
from services.validation import validate_contact
from repositories.payments import top_up_balance
from ui.page_widgets import DirectoryTable, contact_fields, form, money


class GuestsPage(DirectoryTable):
    def __init__(self, employee):
        super().__init__("Гости", ["№", "Логин", "Номер телефона", "Баланс", ""], 140)
        self.employee = employee

    def refresh(self):
        self.fill_table(club.guests(), ("id", "login", "phone", "money_balance"))
        for row, record in enumerate(self.records):
            button = QPushButton("Пополнить")
            button.clicked.connect(lambda checked=False, r=record: self.run(partial(self.deposit,r)))
            self.table.setCellWidget(row,4,button)

    def edit(self, existing):
        record = self.selected() if existing else {}
        fields, login, name, phone = contact_fields(record)
        def validate():
            validate_contact(login.text().strip(), name.text().strip(), phone.text().strip(), staff=False)

        if not form(self,"Редактировать" if existing else "Добавить",fields, validate):
            return
        data = (login.text().strip(), name.text().strip() or None, phone.text().strip() or None)
        club.save_guest(*data, record.get("id"))
        self.refresh()

    def remove(self):
        record = self.selected()
        if QMessageBox.question(self,"Удалить",f"Удалить запись «{record['login']}»?") != QMessageBox.StandardButton.Yes:
            return
        result = club.delete_guest(record["id"])
        if not result:
            raise ValueError("Запись гостя уже удалена.")
        self.refresh()

    def deposit(self, record):
        amount = money()
        amount.setMinimum(0.01)
        method = QComboBox()
        method.addItem("Наличные","cash")
        method.addItem("Карта","card")
        if form(self,"Пополнить баланс — "+record["login"],[("Сумма",amount),("Способ оплаты",method)]):
            top_up_balance(record["id"],self.employee["id"],Decimal(str(amount.value())),method.currentData())
            self.refresh()
