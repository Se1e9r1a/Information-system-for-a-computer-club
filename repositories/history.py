from contextlib import closing

from services.database import get_connection


def get_operation_history():
    with closing(get_connection()) as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT id, client_login, action, pc_number, amount, created_at
            FROM v_operation_history
            ORDER BY created_at DESC, id DESC
        """)
        return cursor.fetchall()
