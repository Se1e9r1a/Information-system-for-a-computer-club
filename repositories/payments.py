from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

PAYMENT_QUERY = """
    SELECT p.id, p.user_id, u.login AS client_login,
           p.session_id, p.employee_id, p.operation_type,
           p.payment_method, p.amount, p.created_at, p.comment
    FROM payments AS p
    LEFT JOIN users AS u ON u.id = p.user_id
"""

def get_all_payments():
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(PAYMENT_QUERY + " ORDER BY p.created_at DESC;")
            return cursor.fetchall()

def get_payment_by_id(payment_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(PAYMENT_QUERY + " WHERE p.id = %s;", (payment_id,))
            return cursor.fetchone()

def get_payments_by_user(user_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                PAYMENT_QUERY + " WHERE p.user_id = %s ORDER BY p.created_at DESC;",
                (user_id,)
            )
            return cursor.fetchall()

def create_payment(user_id, session_id, employee_id,
                   operation_type, payment_method, amount, comment=None):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO payments (
                        user_id, session_id, employee_id,
                        operation_type, payment_method, amount, comment
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (
                    user_id, session_id, employee_id,
                    operation_type, payment_method, amount, comment
                ))
                return cursor.fetchone()[0]

def top_up_balance(user_id, employee_id, amount, payment_method):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE users
                    SET money_balance = money_balance + %s
                    WHERE id = %s;
                """, (amount, user_id))

                if cursor.rowcount == 0:
                    raise ValueError("Клиент не найден")

                cursor.execute("""
                    INSERT INTO payments (
                        user_id, employee_id, operation_type,
                        payment_method, amount
                    )
                    VALUES (%s, %s, 'top_up', %s, %s)
                    RETURNING id;
                """, (user_id, employee_id, payment_method, amount))

                return cursor.fetchone()[0]

def pay_from_balance(user_id, session_id, employee_id, amount):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE users
                    SET money_balance = money_balance - %s
                    WHERE id = %s AND money_balance >= %s;
                """, (amount, user_id, amount))

                if cursor.rowcount == 0:
                    raise ValueError("Клиент не найден или недостаточно средств")

                cursor.execute("""
                    INSERT INTO payments (
                        user_id, session_id, employee_id,
                        operation_type, payment_method, amount
                    )
                    VALUES (%s, %s, %s, 'session_payment', 'money_balance', %s)
                    RETURNING id;
                """, (user_id, session_id, employee_id, amount))

                return cursor.fetchone()[0]