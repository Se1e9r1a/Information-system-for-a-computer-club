from PyQt6.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from PyQt6.QtCore import Qt
from psycopg2 import Error
from services.auth import authenticate_employee

class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.Window)
        self.employee = None
        self.setWindowTitle("Авторизация")
        self.setMinimumSize(900, 600)

        self.setStyleSheet("""
            QDialog {
                background-color: #10141c;
            }

            QWidget#login_panel {
                background-color: #1a2230;
                border: 1px solid #2b3749;
                border-radius: 16px;
            }

            QLabel {
                color: #e8edf5;
                font-size: 14px;
            }

            QLabel#title {
                font-size: 25px;
                font-weight: bold;
                color: #ffffff;
            }

            QLabel#error {
                color: #ff6262;
                font-size: 12px;
            }

            QLineEdit {
                background-color: #111925;
                color: #ffffff;
                border: 1px solid #35445a;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 14px;
                min-height: 28px;
            }

            QLineEdit:focus {
                border: 1px solid #3985f5;
            }

            QPushButton {
                background-color: #2878e8;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 12px;
                font-size: 15px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #3989f5;
            }

            QPushButton:pressed {
                background-color: #1d60bd;
            }
        """)

        self.create_interface()

    def create_interface(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)

        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel = QWidget()
        panel.setObjectName("login_panel")
        panel.setFixedWidth(440)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(40, 35, 40, 35)
        layout.setSpacing(12)
        title = QLabel("Авторизация")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        login_label = QLabel("Введите логин:")
        self.login_input = QLineEdit()
        self.login_input.setMaxLength(50)
        self.login_input.setPlaceholderText("Логин")
        self.login_input.setFixedHeight(46)

        password_label = QLabel("Введите пароль:")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setFixedHeight(46)

        self.error_label = QLabel("")
        self.error_label.setObjectName("error")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.login_button = QPushButton("Войти")
        self.login_button.setFixedHeight(46)
        self.login_button.clicked.connect(self.login)
        self.password_input.returnPressed.connect(self.login)
        self.login_input.returnPressed.connect(
            self.password_input.setFocus
        )

        layout.addWidget(title)
        layout.addSpacing(20)
        layout.addWidget(login_label)
        layout.addWidget(self.login_input)
        layout.addWidget(password_label)
        layout.addWidget(self.password_input)
        layout.addWidget(self.error_label)
        layout.addSpacing(10)
        layout.addWidget(self.login_button)
        main_layout.addWidget(panel)

    def login(self):
        login = self.login_input.text().strip()
        password = self.password_input.text()

        if not login or not password:
            self.error_label.setText("Заполните логин и пароль")
            return
        try:
            employee = authenticate_employee(login, password)
        except Error:
            self.error_label.setText("Не удалось подключиться к базе данных. Попробуйте ещё раз.")
            return

        if employee is None:
            self.error_label.setText("Неверный логин или пароль")
            self.password_input.clear()
            self.password_input.setFocus()
            return
        self.employee = employee
        self.accept()
