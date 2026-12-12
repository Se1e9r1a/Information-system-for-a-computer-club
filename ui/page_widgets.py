from functools import partial

from psycopg2 import Error
from PyQt6.QtCore import Qt, QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QHeaderView, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)


def restrict_characters(widget, pattern, hint):
    expression = QRegularExpression(pattern)
    expression.setPatternOptions(QRegularExpression.PatternOption.UseUnicodePropertiesOption)
    widget.setValidator(QRegularExpressionValidator(expression, widget))
    widget.setToolTip(hint)


def form(parent, title, fields, validate=None):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QFormLayout(dialog)
    for label, widget in fields:
        layout.addRow(label, widget)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    error = QLabel()
    error.setWordWrap(True)
    error.hide()
    layout.addRow(error)

    def accept():
        try:
            if validate:
                validate()
        except ValueError as exc:
            error.setText(str(exc))
            error.show()
            return
        dialog.accept()

    buttons.accepted.connect(accept)
    buttons.rejected.connect(dialog.reject)
    layout.addRow(buttons)
    accepted = dialog.exec()
    # The caller reads the field values after the dialog closes.
    for _, widget in fields:
        widget.setParent(None)
    return accepted


def money():
    box = QDoubleSpinBox()
    box.setRange(0, 9999999999.99)
    box.setSuffix(" ₽")
    return box


class Page(QWidget):
    def __init__(self, title):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body = QWidget()
        body.setMaximumWidth(960)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        outer.addWidget(body)
        self.layout_box = QVBoxLayout(body)
        self.layout_box.setContentsMargins(22, 18, 22, 18)
        self.layout_box.setSpacing(12)
        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size:24px;font-weight:bold")
        self.layout_box.addWidget(label)
        self.message = QLabel()
        self.layout_box.addWidget(self.message)
        self.setStyleSheet("""
            QTableWidget,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {
                background:#243249;color:white;padding:5px;
            }
            QHeaderView::section,QPushButton {background:#31445e;color:white;padding:7px;}
            QGroupBox {border:1px solid #485a70;border-radius:10px;margin-top:14px;padding:12px;}
            QLabel {background:transparent;}
            QGroupBox {background:#202c3e; font-size:16px; font-weight:600;}
            QGroupBox::title {subcontrol-origin:margin;left:14px;color:#bcd6fa;}
            QPushButton {border-radius:7px;padding:7px 14px;}
            QPushButton:hover {background:#405d7e;}
            QTableWidget {gridline-color:#374961;selection-background-color:#305a84;}
            QScrollBar:horizontal {height:9px;background:#192535;}
            QScrollBar::handle:horizontal {background:#526d8c;border-radius:4px;min-width:30px;}
            QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;}
        """)

    def run(self, action):
        try:
            self.message.clear()
            action()
        except Error as exc:
            self.message.setText("Операция не выполнена. Проверьте подключение и данные.")
            if exc.pgcode == "23505":
                self.message.setText("Запись с таким логином или названием уже существует.")
        except ValueError as exc:
            self.message.setText(str(exc))

    def showEvent(self, event):
        super().showEvent(event)
        self.run(self.refresh)

    def actions(self, commands):
        bar = QHBoxLayout()
        bar.addStretch()
        for title, action in commands:
            button = QPushButton(title)
            button.clicked.connect(lambda checked=False, fn=action: self.run(fn))
            bar.addWidget(button)
        bar.addStretch()
        self.layout_box.addLayout(bar)


class DirectoryTable(Page):
    def __init__(self, title, headers, table_height):
        super().__init__(title)
        self.records = []
        self.table_height = table_height
        self.table = QTableWidget(0,len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.layout_box.addWidget(self.table, alignment=Qt.AlignmentFlag.AlignCenter)
        self.actions([("Добавить",partial(self.edit, False)), ("Редактировать",partial(self.edit, True)),
                      ("Удалить",self.remove)])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.table.setFixedWidth(min(916, round(self.width() * 454 / 510)))
        self.table.setFixedHeight(max(145, round(self.height() * self.table_height / 310)))

    def fill_table(self, records, keys):
        self.records = records
        self.table.setRowCount(len(self.records))
        for row, record in enumerate(self.records):
            for col, key in enumerate(keys):
                self.table.setItem(row,col,QTableWidgetItem(str(record[key] if record[key] is not None else "—")))

    def selected(self):
        row = self.table.currentRow()
        if row < 0:
            raise ValueError("Выберите строку.")
        return self.records[row]


def contact_fields(record):
    login = QLineEdit(record.get("login") or "")
    name = QLineEdit(record.get("full_name") or "")
    phone = QLineEdit(record.get("phone") or "")
    phone.setPlaceholderText("+7 (999) 123-45-67")
    restrict_characters(login, r"[\w.-]*", "Буквы, цифры, точка, дефис и подчёркивание")
    restrict_characters(name, r"[\p{L} '’‐‑-]*", "Буквы, пробел, дефис и апостроф")
    restrict_characters(phone, r"[+0-9() -]*", "+7 (999) 123-45-67 или 89991234567")
    for widget, limit in [(login,50),(name,150),(phone,30)]:
        widget.setMaxLength(limit)
    fields = [("Логин",login),("ФИО",name),("Номер телефона",phone)]
    return fields, login, name, phone
