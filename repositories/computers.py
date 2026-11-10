from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

COMPUTER_QUERY = """
    SELECT c.id, c.pc_number, c.status, c.description,
           h.id AS hall_id, h.name AS hall_name
    FROM computers AS c
    JOIN halls AS h ON h.id = c.hall_id
"""

def get_all_computers():
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(COMPUTER_QUERY + " ORDER BY c.pc_number;")
            return cursor.fetchall()

def get_computer_by_id(computer_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(COMPUTER_QUERY + " WHERE c.id = %s;", (computer_id,))
            return cursor.fetchone()

def get_computers_by_hall(hall_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                COMPUTER_QUERY + " WHERE c.hall_id = %s ORDER BY c.pc_number;",
                (hall_id,)
            )
            return cursor.fetchall()

def update_computer_status(computer_id, status):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE computers SET status = %s WHERE id = %s RETURNING id;",
                    (status, computer_id)
                )
                return cursor.fetchone() is not None
