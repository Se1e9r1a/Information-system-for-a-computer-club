from services.database import database_cursor
from services.validation import validate_tariff_name
from psycopg2.errors import ForeignKeyViolation

TARIFF_QUERY = """
    SELECT t.id, t.name, t.tariff_type, t.duration_minutes,
           t.start_time, t.end_time, t.price, t.is_active,
           t.hall_id, h.name AS hall_name
    FROM tariffs AS t
    JOIN halls AS h ON h.id = t.hall_id
"""

def get_all_tariffs():
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(TARIFF_QUERY + """
            ORDER BY h.id,
                     (t.tariff_type = 'night'),
                     COALESCE(t.duration_minutes, 60),
                     t.id;
        """)
        return cursor.fetchall()

def get_tariff_by_id(tariff_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(TARIFF_QUERY + " WHERE t.id = %s;", (tariff_id,))
        return cursor.fetchone()

def get_tariffs_by_hall(hall_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(
            TARIFF_QUERY + " WHERE t.hall_id = %s ORDER BY t.id;",
            (hall_id,)
        )
        return cursor.fetchall()

def get_active_tariffs_by_hall(hall_id):
    with database_cursor(as_dict=True) as cursor:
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
    validate_tariff_name(name)
    with database_cursor() as cursor:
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
    validate_tariff_name(name)
    with database_cursor() as cursor:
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

def delete_tariff(tariff_id):
    try:
        with database_cursor() as cursor:
            cursor.execute("DELETE FROM reservations WHERE tariff_id=%s AND ends_at <= clock_timestamp()",
                           (tariff_id,))
            cursor.execute("DELETE FROM tariffs WHERE id = %s", (tariff_id,))
            return cursor.rowcount == 1
    except ForeignKeyViolation as exc:
        raise ValueError("Тариф используется в игровом сеансе или бронировании.") from exc
