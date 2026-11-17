import sys
from PyQt6.QtWidgets import QApplication
from ui.windows.login_window import LoginWindow
from ui.windows.main_window import MainWindow

def main():
    app = QApplication(sys.argv)

    login_window = LoginWindow()

    if login_window.exec():
        employee = login_window.employee

        if employee:
            main_window = MainWindow(employee)
            main_window.showMaximized()

            sys.exit(app.exec())

    sys.exit(0)

if __name__ == "__main__":
    main()