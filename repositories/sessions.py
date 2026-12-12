from datetime import datetime, timedelta

from services.database import database_cursor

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
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(
            SESSION_QUERY + " WHERE s.status = 'active' ORDER BY s.start_time;"
        )
        return cursor.fetchall()


def get_session_by_id(session_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(
            SESSION_QUERY + " WHERE s.id = %s;", (session_id,)
        )
        return cursor.fetchone()


def reservations_for_pc(computer_id):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute("SET LOCAL TIME ZONE 'Europe/Moscow'")
        cursor.execute("""
            SELECT r.*, u.login, t.name FROM reservations r
            JOIN users u ON u.id = r.user_id JOIN tariffs t ON t.id = r.tariff_id
            WHERE r.computer_id = %s AND r.ends_at > clock_timestamp()
            ORDER BY r.starts_at
        """, (computer_id,))
        return cursor.fetchall()


def cancel_reservation(computer_id, reservation_id):
    with database_cursor() as cursor:
        cursor.execute("SELECT id FROM computers WHERE id=%s FOR UPDATE", (computer_id,))
        cursor.execute("DELETE FROM reservations WHERE id=%s AND computer_id=%s",
                       (reservation_id, computer_id))
        if not cursor.rowcount:
            raise ValueError("Эта бронь уже закрыта.")


def start_session(computer_id, tariff_id, planned_hours=1, user_id=None, started_by=None,
                  *, booking_time=None, reservation_id=None, charge=False, payment_method="money_balance"):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute("SET LOCAL TIME ZONE 'Europe/Moscow'")
        cursor.execute("SELECT hall_id, status FROM computers WHERE id=%s FOR UPDATE", (computer_id,))
        pc = cursor.fetchone()
        if not pc or pc["status"] in ("maintenance", "blocked"):
            raise ValueError("Компьютер недоступен.")
        cursor.execute("SELECT clock_timestamp() AS now")
        now = cursor.fetchone()["now"]
        cursor.execute("""UPDATE sessions SET status='completed', actual_end_time=planned_end_time
                          WHERE computer_id=%s AND status='active' AND planned_end_time <= %s""",
                       (computer_id, now))
        if cursor.rowcount:
            cursor.execute("UPDATE computers SET status='ended' WHERE id=%s", (computer_id,))
            pc["status"] = "ended"
        cursor.execute("DELETE FROM reservations WHERE computer_id=%s AND ends_at <= %s", (computer_id, now))
        start = now
        if reservation_id is not None:
            cursor.execute("SELECT * FROM reservations WHERE id=%s AND computer_id=%s",
                           (reservation_id, computer_id))
            reservation = cursor.fetchone()
            if not reservation:
                raise ValueError("Бронь истекла или уже закрыта.")
            if now < reservation["starts_at"]:
                raise ValueError("Время начала брони ещё не наступило.")
            user_id, tariff_id = reservation["user_id"], reservation["tariff_id"]
            minutes, price, cost = reservation["minutes"], reservation["unit_price"], reservation["cost"]
            charge = True
            payment_method = "money_balance"
        else:
            cursor.execute("""SELECT * FROM tariffs WHERE id=%s AND hall_id=%s AND is_active FOR SHARE""",
                           (tariff_id, pc["hall_id"]))
            tariff = cursor.fetchone()
            if not tariff:
                raise ValueError("Тариф недоступен для этого зала.")
            if booking_time is not None:
                start = datetime.combine(now.date(), booking_time, now.tzinfo)
                if start <= now:
                    raise ValueError("Выберите время сегодня позже текущего.")
            if tariff["tariff_type"] == "night" and (start.hour, start.minute) != (22, 0):
                raise ValueError("Ночной пакет начинается в 22:00.")
            price = tariff["price"]
            minutes, cost = tariff["duration_minutes"], price
            if tariff["tariff_type"] == "hourly":
                if type(planned_hours) is not int or planned_hours < 1:
                    raise ValueError("Укажите количество полных часов.")
                minutes, cost = planned_hours * 60, price * planned_hours
        end = start + timedelta(minutes=minutes)
        if cost > 9999999999.99:
            raise ValueError("Итоговая стоимость превышает допустимую сумму.")
        if reservation_id is None and tariff["tariff_type"] == "night":
            end = end.replace(second=0, microsecond=0)
        if reservation_id is not None:
            # A late arrival does not extend the reserved slot.
            end = reservation["ends_at"]
        cursor.execute("""
            SELECT 1 FROM reservations WHERE computer_id=%s AND id IS DISTINCT FROM %s
              AND starts_at < %s AND ends_at > %s
            UNION ALL
            SELECT 1 FROM sessions WHERE computer_id=%s AND status='active'
              AND start_time < %s AND planned_end_time > %s
        """, (computer_id, reservation_id, end, start, computer_id, end, start))
        if cursor.fetchone():
            raise ValueError("На это время компьютер уже занят.")
        if booking_time is not None:
            if user_id is None:
                raise ValueError("Для брони выберите гостя.")
            cursor.execute("""INSERT INTO reservations(computer_id,user_id,tariff_id,starts_at,ends_at,minutes,unit_price,cost)
                              VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                           (computer_id,user_id,tariff_id,start,end,minutes,price,cost))
            return cursor.fetchone()["id"]
        if pc["status"] == "busy":
            raise ValueError("Компьютер занят.")
        cursor.execute("""INSERT INTO sessions(computer_id,user_id,tariff_id,started_by,start_time,
                              planned_end_time,planned_minutes,tariff_price_at_start,total_cost)
                          VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                       (computer_id,user_id,tariff_id,started_by,start,end,minutes,price,cost))
        session_id = cursor.fetchone()["id"]
        if charge:
            if payment_method == "money_balance":
                cursor.execute("""UPDATE users SET money_balance=money_balance-%s
                                  WHERE id=%s AND money_balance >= %s""", (cost,user_id,cost))
                if not cursor.rowcount:
                    raise ValueError("Недостаточно средств на балансе гостя.")
            elif payment_method not in ("cash", "card"):
                raise ValueError("Выберите способ оплаты.")
            payment_id = None
            if cost:
                cursor.execute("""INSERT INTO payments(user_id,session_id,employee_id,operation_type,payment_method,amount)
                                  VALUES (%s,%s,%s,'session_payment',%s,%s) RETURNING id""",
                               (user_id,session_id,started_by,payment_method,cost))
                payment_id = cursor.fetchone()["id"]
            cursor.execute("""INSERT INTO operation_history(employee_id,client_id,computer_id,session_id,payment_id,action)
                              VALUES (%s,%s,%s,%s,%s,'Покупка сеанса')""",
                           (started_by,user_id,computer_id,session_id,payment_id))
        if reservation_id is not None:
            cursor.execute("DELETE FROM reservations WHERE id=%s", (reservation_id,))
        cursor.execute("UPDATE computers SET status='busy' WHERE id=%s", (computer_id,))
        return session_id

def finish_session(session_id, force=False):
    with database_cursor() as cursor:
        cursor.execute("""SELECT id FROM computers
                          WHERE id=(SELECT computer_id FROM sessions WHERE id=%s) FOR UPDATE""",
                       (session_id,))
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
            SET status = %s, actual_end_time = LEAST(clock_timestamp(), planned_end_time)
            WHERE id = %s;
        """, (status, session_id))

        cursor.execute(
            "UPDATE computers SET status = 'ended' WHERE id = %s;",
            (session[0],)
        )
        return True

def get_session_history(limit=100):
    with database_cursor(as_dict=True) as cursor:
        cursor.execute(
            SESSION_QUERY + " ORDER BY s.start_time DESC LIMIT %s;",
            (limit,)
        )
        return cursor.fetchall()
