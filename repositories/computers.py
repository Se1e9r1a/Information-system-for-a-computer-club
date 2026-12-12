from services.database import database_cursor

COMPUTER_QUERY = """
    SELECT c.id, c.pc_number, c.status, c.description,
           h.id AS hall_id, h.name AS hall_name,
           (SELECT s.id FROM sessions s WHERE s.computer_id=c.id AND s.status='active') AS session_id
    FROM computers AS c
    JOIN halls AS h ON h.id = c.hall_id
"""

def get_all_computers():
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(COMPUTER_QUERY + " ORDER BY c.pc_number;")
        return cursor.fetchall()

def get_computer_by_id(computer_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute("SELECT id FROM computers WHERE id=%s FOR UPDATE", (computer_id,))
        cursor.execute("""UPDATE sessions SET status='completed', actual_end_time=planned_end_time
                          WHERE computer_id=%s AND status='active' AND planned_end_time <= clock_timestamp()""",
                       (computer_id,))
        if cursor.rowcount:
            cursor.execute("UPDATE computers SET status='ended' WHERE id=%s AND status='busy'", (computer_id,))
        cursor.execute(COMPUTER_QUERY + " WHERE c.id = %s;", (computer_id,))
        return cursor.fetchone()

def get_computers_by_hall(hall_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(
            COMPUTER_QUERY + " WHERE c.hall_id = %s ORDER BY c.pc_number;",
            (hall_id,)
        )
        return cursor.fetchall()

def update_computer_status(computer_id, status):
    if status not in ("free", "blocked", "maintenance"):
        raise ValueError("Выберите доступный статус компьютера.")
    with database_cursor() as cursor:
        cursor.execute("SELECT id FROM computers WHERE id=%s FOR UPDATE", (computer_id,))
        if not cursor.fetchone():
            raise ValueError("Компьютер не найден.")
        cursor.execute("SELECT id FROM sessions WHERE computer_id=%s AND status='active'", (computer_id,))
        if cursor.fetchone():
            raise ValueError("Сначала завершите текущий сеанс.")
        cursor.execute(
            "UPDATE computers SET status = %s WHERE id = %s RETURNING id;",
            (status, computer_id)
        )
        return cursor.fetchone() is not None
