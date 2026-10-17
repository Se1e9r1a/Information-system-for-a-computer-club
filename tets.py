from services.database import get_connection

connection = None

try:
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT current_database(), current_user;")
    print(cursor.fetchone())
    cursor.close()
    print("Подключение успешно")

except Exception as error:
    print(f"Ошибка подключения: {error}")

finally:
    if connection:
        connection.close()