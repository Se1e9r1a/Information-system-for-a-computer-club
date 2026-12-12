from decimal import Decimal
from functools import partial

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextLayout, QTextOption
from PyQt6.QtWidgets import (
    QButtonGroup, QComboBox, QGridLayout, QGroupBox, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from repositories import club, tariffs
from services.permission import has_permission
from services.validation import TARIFF_CHARACTERS, validate_tariff_name
from ui.page_widgets import Page, form, money, restrict_characters


class TariffsPage(Page):
    def __init__(self, employee):
        super().__init__("Тарифы")
        self.manager = has_permission(employee,"tariffs.manage")
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setMinimumHeight(220)
        self.layout_box.addWidget(self.scroll)
        self.cards = []
        self.selected = None
        if self.manager:
            self.actions([("Добавить",partial(self.edit,False)),("Редактировать",partial(self.edit,True)),
                          ("Удалить",self.remove)])

    def refresh(self):
        self.selected = None
        self.halls = club.halls()
        records = tariffs.get_all_tariffs()
        content = QWidget()
        self.grid = QGridLayout(content)
        self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cards = []
        group = QButtonGroup(content)
        for hall in self.halls:
            card = QGroupBox(hall["name"])
            card.setStyleSheet("""
                QGroupBox {font-size:21px; font-weight:700; padding-top:14px;}
                QGroupBox::title {subcontrol-position:top center; left:0px;}
            """)
            layout = QVBoxLayout(card)
            layout.setSpacing(3)
            for row in records:
                if row["hall_id"] != hall["id"] or not (self.manager or row["is_active"]):
                    continue
                suffix = "" if row["is_active"] else " · неактивен"
                button = QPushButton(f"{row['name']}\n{row['price']} ₽{suffix}")
                button.setToolTip(row["name"])
                button.setProperty("priceLine", f"{row['price']} ₽{suffix}")
                button.setCheckable(True)
                button.setStyleSheet("""
                    QPushButton {text-align:left;background:transparent;padding:4px;font-size:14px;color:#dce6f3;}
                    QPushButton:hover {background:#293b53;}
                    QPushButton:checked {background:#305a84;}
                """)
                group.addButton(button)
                button.clicked.connect(lambda checked, record=row: self.select(record))
                layout.addWidget(button)
            self.cards.append(card)
        self.scroll.setWidget(content)
        self.arrange_cards()

    def select(self, record):
        self.selected = record

    def arrange_cards(self):
        if not self.cards:
            return
        width = self.scroll.viewport().width()
        card_width = max(132, round(self.width() * 120 / 510))
        gap = max(8, round(self.width() * 35 / 510))
        self.grid.setHorizontalSpacing(gap)
        columns = max(1, min(3, (width - 18 + gap) // (card_width + gap)))
        for index, card in enumerate(self.cards):
            card.setFixedWidth(card_width)
            margins = card.layout().contentsMargins()
            available = max(1, card.contentsRect().width() - margins.left() - margins.right() - 10)
            for button in card.findChildren(QPushButton):
                lines = []
                for value in (button.toolTip(), button.property("priceLine")):
                    layout = QTextLayout(value, button.font())
                    options = QTextOption()
                    options.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
                    layout.setTextOption(options)
                    encoded = value.encode("utf-16-le")
                    layout.beginLayout()
                    while (line := layout.createLine()).isValid():
                        line.setLineWidth(available)
                        start = line.textStart() * 2
                        end = start + line.textLength() * 2
                        lines.append(encoded[start:end].decode("utf-16-le").rstrip())
                    layout.endLayout()
                button.setText("\n".join(lines).replace("&", "&&"))
                button.setFixedHeight(button.fontMetrics().lineSpacing() * len(lines) + 12)
            self.grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
        self.scroll.setMinimumHeight(min(290, self.grid.sizeHint().height() + 4))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange_cards()

    def edit(self, existing):
        if existing and not self.selected:
            raise ValueError("Выберите тариф.")
        row = self.selected if existing else {}
        hall = QComboBox()
        for h in self.halls:
            hall.addItem(h["name"],h["id"])
        if existing:
            hall.setCurrentIndex(hall.findData(row["hall_id"]))
            hall.setEnabled(False)
        name = QLineEdit(row.get("name",""))
        name.setMaxLength(100)
        restrict_characters(name, TARIFF_CHARACTERS + "*", "Название тарифа, например «Ночь 22:00–08:00»")
        kind = QComboBox()
        for label,key in [("Почасовой","hourly"),("Пакет","package"),("Ночной 22:00–08:00","night")]:
            kind.addItem(label,key)
        kind.setCurrentIndex(kind.findData(row.get("tariff_type","hourly")))
        hours = QSpinBox()
        hours.setRange(1,10000)
        hours.setValue(max(1,(row.get("duration_minutes") or 60)//60))
        hours.setEnabled(kind.currentData()=="package")
        kind.currentIndexChanged.connect(lambda: hours.setEnabled(kind.currentData()=="package"))
        price = money()
        price.setMinimum(0.01)
        price.setValue(float(row.get("price",0)))
        if not form(self,"Тариф",[("Зал",hall),("Название",name),("Тип",kind),("Часов в пакете",hours),
                                  ("Цена",price)], lambda: validate_tariff_name(name.text().strip())):
            return
        if not name.text().strip() or hall.currentData() is None:
            raise ValueError("Укажите зал и название тарифа.")
        night = kind.currentData()=="night"
        duration = 600 if night else hours.value()*60 if kind.currentData()=="package" else None
        args = (name.text().strip(),kind.currentData(),Decimal(str(price.value())),duration,
                "22:00" if night else None,"08:00" if night else None,row.get("is_active", True))
        if existing:
            tariffs.update_tariff(row["id"],*args)
        else:
            tariffs.create_tariff(hall.currentData(),*args)
        self.refresh()

    def remove(self):
        if not self.selected:
            raise ValueError("Выберите тариф.")
        if QMessageBox.question(self, "Удалить тариф", f"Удалить тариф «{self.selected['name']}»?") == QMessageBox.StandardButton.Yes:
            deleted = tariffs.delete_tariff(self.selected["id"])
            self.refresh()
            if not deleted:
                raise ValueError("Этот тариф уже удалён.")
