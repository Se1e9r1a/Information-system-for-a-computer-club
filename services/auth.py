import bcrypt
from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

def authenticate_employee(login, password):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, login, password_hash, full_name, role
                FROM employees
                WHERE login = %s AND is_active = TRUE;
            """, (login,))
            employee = cursor.fetchone()

    if not employee:
        return None
    try:
        password_correct = bcrypt.checkpw(
            password.encode("utf-8"),
            employee["password_hash"].encode("utf-8")
        )
    except (ValueError, TypeError):
        return None

    if not password_correct:
        return None
    
    del employee["password_hash"]
    return employee