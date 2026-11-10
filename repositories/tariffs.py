from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

TARIFF_QUERY = """
    SELECT t.id, t.name, t.tariff_type, t.duration_minutes,
           t.start_time, t.end_time, t.price, t.is_active,
           t.hall_id, h.name AS hall_name
    FROM tariffs AS t
    JOIN halls AS h ON h.id = t.hall_id
"""

def get_all_tariffs():
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(TARIFF_QUERY + " ORDER BY h.id, t.id;")
            return cursor.fetchall()

def get_tariff_by_id(tariff_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(TARIFF_QUERY + " WHERE t.id = %s;", (tariff_id,))
            return cursor.fetchone()

def get_tariffs_by_hall(hall_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                TARIFF_QUERY + " WHERE t.hall_id = %s ORDER BY t.id;",
                (hall_id,)
            )
            return cursor.fetchall()

def get_active_tariffs_by_hall(hall_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                TARIFF_QUERY + """
                    WHERE t.hall_id = %s AND t.is_active = TRUE
                    ORDER BY t.id;
                """,
                (hall_id,)
            )
            return cursor.fetchall()

def create_tariff(hall_id, name, tariff_type, price, duration_minutes=None,
                  start_time=None, end_time=None, is_active=False):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO tariffs
                        (hall_id, name, tariff_type, price, duration_minutes,
                         start_time, end_time, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (hall_id, name, tariff_type, price, duration_minutes,
                      start_time, end_time, is_active))
                return cursor.fetchone()[0]

def update_tariff(tariff_id, name, tariff_type, price, duration_minutes=None,
                  start_time=None, end_time=None, is_active=False):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE tariffs
                    SET name = %s, tariff_type = %s, price = %s,
                        duration_minutes = %s, start_time = %s,
                        end_time = %s, is_active = %s
                    WHERE id = %s
                    RETURNING id;
                """, (name, tariff_type, price, duration_minutes,
                      start_time, end_time, is_active, tariff_id))
                return cursor.fetchone() is not None

def deactivate_tariff(tariff_id):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE tariffs
                    SET is_active = FALSE
                    WHERE id = %s
                    RETURNING id;
                """, (tariff_id,))
                return cursor.fetchone() is not None