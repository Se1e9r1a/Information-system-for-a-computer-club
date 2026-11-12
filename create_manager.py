from contextlib import closing
from getpass import getpass
import bcrypt
from services.database import get_connection

def create_manager():
    login = input("Логин управляющего: ").strip()
    full_name = input("ФИО управляющего: ").strip()
    password = getpass("Пароль: ")
    password_confirm = getpass("Повторите пароль: ")

    if not login or not full_name or not password:
        print("Заполните все поля")
        return
    if password != password_confirm:
        print("Пароли не совпадают")
        return

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM employees;")

                if cursor.fetchone()[0] > 0:
                    print("В системе уже есть сотрудники")
                    return
                cursor.execute("""
                    INSERT INTO employees (
                        login, password_hash, full_name, role
                    )
                    VALUES (%s, %s, %s, 'manager');
                """, (login, password_hash, full_name))
    print("Учётная запись управляющего создана")

if __name__ == "__main__":
    create_manager()