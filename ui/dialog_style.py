DIALOG_STYLE = """
QDialog {
    background-color: #202c3e;
    color: #e8edf7;
}

QLabel {
    color: #e8edf7;
    font-size: 14px;
    border: none;
    background: transparent;
}

QPushButton {
    background-color: #3478c9;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 9px 20px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #438ee5;
}
QTabWidget::pane, QTabWidget > QStackedWidget > QWidget {
    background: #202c3e;
}
QTabBar::tab, QComboBox, QSpinBox, QTimeEdit, QComboBox QAbstractItemView {
    background: #243249; color: #e8edf7; padding: 5px 9px;
}
QTabBar::tab:selected { background: #314b69; }
QPushButton:disabled { background: #304054; color: #a4afbd; }
"""
