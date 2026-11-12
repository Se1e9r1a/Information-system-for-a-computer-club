import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from ui.windows.login_window import LoginWindow

def main():
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.showMaximized()

    if window.exec():
        employee = window.employee
        role_names = {
            "manager": "Управляющий",
            "admin": "Администратор",
        }
        QMessageBox.information(
            None,
            "Авторизация",
            f"Добро пожаловать, {employee['full_name']}!\n"
            f"Ваша роль: {role_names.get(employee['role'], employee['role'])}"
        )
    sys.exit(0)

if __name__ == "__main__":
    main()