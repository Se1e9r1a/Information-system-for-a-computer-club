import re


LOGIN = r"[\w.-]{1,50}"
LETTER = r"[^\W\d_]"
NAME = rf"{LETTER}+(?:[ '’‐‑-]{LETTER}+)*"
PHONE = r"(?:\+7|8) ?(?:\([0-9]{3}\)|[0-9]{3})[ -]?[0-9]{3}[ -]?[0-9]{2}[ -]?[0-9]{2}"
TARIFF_CHARACTERS = r"""[\w .,:+()/«»"'&%№‐‑–—-]"""


def validate_contact(login, name, phone, *, staff):
    if not re.fullmatch(LOGIN, login) or not any(c.isalnum() for c in login):
        raise ValueError("Логин должен содержать букву или цифру. Разрешены также точка, дефис и подчёркивание.")
    if (staff or name) and (not name or len(name) > 150 or not re.fullmatch(NAME, name)):
        raise ValueError("Введите ФИО буквами. Части имени можно разделить пробелом, дефисом или апострофом.")
    return format_phone(phone)


def format_phone(phone):
    if not re.fullmatch(PHONE, phone or ""):
        raise ValueError("Введите телефон полностью, например +7 (999) 123-45-67 или 89991234567.")
    digits = re.sub(r"[^0-9]", "", phone)[1:]
    return f"+7 ({digits[:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:]}"


def validate_tariff_name(name):
    if not re.fullmatch(TARIFF_CHARACTERS + "{1,100}", name) or not any(c.isalnum() for c in name):
        raise ValueError("Введите название тарифа с буквой или цифрой. Допустимы пробелы и знаки пунктуации.")
