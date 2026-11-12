from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

def get_all_admins():
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, login, full_name, is_active, created_at
                FROM employees
                WHERE role = 'admin'
                ORDER BY id;
            """)
            return cursor.fetchall()

def get_admin_by_id(employee_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, login, full_name, is_active, created_at
                FROM employees
                WHERE id = %s AND role = 'admin';
            """, (employee_id,))
            return cursor.fetchone()

def create_admin(login, password_hash, full_name):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO employees (
                        login, password_hash, full_name, role
                    )
                    VALUES (%s, %s, %s, 'admin')
                    RETURNING id;
                """, (login, password_hash, full_name))
                return cursor.fetchone()[0]

def update_admin(employee_id, login, full_name):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE employees
                    SET login = %s, full_name = %s
                    WHERE id = %s AND role = 'admin'
                    RETURNING id;
                """, (login, full_name, employee_id))
                return cursor.fetchone() is not None

def update_admin_password(employee_id, password_hash):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE employees
                    SET password_hash = %s
                    WHERE id = %s AND role = 'admin'
                    RETURNING id;
                """, (password_hash, employee_id))
                return cursor.fetchone() is not None

def set_admin_active(employee_id, is_active):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE employees
                    SET is_active = %s
                    WHERE id = %s AND role = 'admin'
                    RETURNING id;
                """, (is_active, employee_id))
                return cursor.fetchone() is not None