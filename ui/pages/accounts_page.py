import bcrypt
from services.validation import validate_contact
from PyQt6.QtWidgets import QLineEdit, QMessageBox

from repositories import club, employees
from ui.page_widgets import DirectoryTable, contact_fields, form


class AccountsPage(DirectoryTable):
    def __init__(self):
        super().__init__("Учётные записи", ["№", "ФИО", "Номер телефона"], 115)

    def refresh(self):
        self.fill_table(club.accounts(), ("id", "full_name", "phone"))

    def edit(self, existing):
        record = self.selected() if existing else {}
        fields, login, name, phone = contact_fields(record)
        password = QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        fields.append(("Новый пароль" if existing else "Пароль",password))
        def validate():
            validate_contact(login.text().strip(), name.text().strip(), phone.text().strip(), staff=True)
            raw = password.text().encode()
            if raw and not password.text().strip():
                raise ValueError("Пароль не может состоять только из пробелов.")
            if len(raw) > 72 or (not existing and not raw):
                raise ValueError("Укажите пароль длиной до 72 байт.")

        if not form(self,"Редактировать" if existing else "Добавить",fields, validate):
            return
        data = (login.text().strip(), name.text().strip() or None, phone.text().strip() or None)
        raw = password.text().encode()
        digest = bcrypt.hashpw(raw,bcrypt.gensalt()).decode() if raw else None
        club.save_account(*data, digest, record.get("id"))
        self.refresh()

    def remove(self):
        record = self.selected()
        if QMessageBox.question(self,"Удалить",f"Удалить запись «{record['login']}»?") != QMessageBox.StandardButton.Yes:
            return
        employees.set_admin_active(record["id"],False)
        self.refresh()
