from contextlib import closing
from psycopg2.extras import RealDictCursor
from services.database import get_connection

SESSION_QUERY = """
    SELECT s.id, s.computer_id, c.pc_number, h.name AS hall_name,
           s.user_id, u.login AS client_login, s.tariff_id,
           t.name AS tariff_name, s.start_time, s.planned_end_time,
           s.actual_end_time, s.planned_minutes, s.total_cost, s.status
    FROM sessions AS s
    JOIN computers AS c ON c.id = s.computer_id
    JOIN halls AS h ON h.id = c.hall_id
    JOIN tariffs AS t ON t.id = s.tariff_id
    LEFT JOIN users AS u ON u.id = s.user_id
"""

def get_active_sessions():
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                SESSION_QUERY + " WHERE s.status = 'active' ORDER BY s.start_time;"
            )
            return cursor.fetchall()


def get_session_by_id(session_id):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                SESSION_QUERY + " WHERE s.id = %s;", (session_id,)
            )
            return cursor.fetchone()


def start_session(computer_id, tariff_id, planned_hours=1,
                  user_id=None, started_by=None):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    "SELECT hall_id, status FROM computers WHERE id = %s FOR UPDATE;",
                    (computer_id,)
                )
                computer = cursor.fetchone()

                if not computer or computer["status"] not in ("free", "ended"):
                    raise ValueError("Компьютер недоступен")

                cursor.execute("""
                    SELECT hall_id, tariff_type, duration_minutes, price
                    FROM tariffs
                    WHERE id = %s AND is_active = TRUE;
                """, (tariff_id,))
                tariff = cursor.fetchone()

                if not tariff or tariff["hall_id"] != computer["hall_id"]:
                    raise ValueError("Тариф недоступен для этого компьютера")

                if tariff["tariff_type"] == "hourly":
                    if not isinstance(planned_hours, int) or isinstance(planned_hours, bool) or planned_hours < 1:
                        raise ValueError("Укажите количество полных часов")

                    minutes = planned_hours * 60
                    cost = tariff["price"] * planned_hours
                else:
                    minutes = tariff["duration_minutes"]
                    cost = tariff["price"]

                cursor.execute("""
                    INSERT INTO sessions (
                        computer_id, user_id, tariff_id, started_by,
                        planned_end_time, planned_minutes,
                        tariff_price_at_start, total_cost
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        CURRENT_TIMESTAMP + (%s * INTERVAL '1 minute'),
                        %s, %s, %s
                    )
                    RETURNING id;
                """, (
                    computer_id, user_id, tariff_id, started_by,
                    minutes, minutes, tariff["price"], cost
                ))
                session_id = cursor.fetchone()["id"]

                cursor.execute(
                    "UPDATE computers SET status = 'busy' WHERE id = %s;",
                    (computer_id,)
                )
                return session_id

def finish_session(session_id, force=False):
    with closing(get_connection()) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT computer_id
                    FROM sessions
                    WHERE id = %s AND status = 'active'
                    FOR UPDATE;
                """, (session_id,))
                session = cursor.fetchone()

                if not session:
                    raise ValueError("Активный сеанс не найден")

                status = "force_terminated" if force else "completed"

                cursor.execute("""
                    UPDATE sessions
                    SET status = %s, actual_end_time = CURRENT_TIMESTAMP
                    WHERE id = %s;
                """, (status, session_id))

                cursor.execute(
                    "UPDATE computers SET status = 'ended' WHERE id = %s;",
                    (session[0],)
                )
                return True

def get_session_history(limit=100):
    with closing(get_connection()) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                SESSION_QUERY + " ORDER BY s.start_time DESC LIMIT %s;",
                (limit,)
            )
            return cursor.fetchall()