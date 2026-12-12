from services.database import database_cursor
from services.validation import validate_contact


def rows(sql, params=()):
    with database_cursor(as_dict=True) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def guests():
    return rows("SELECT id, login, full_name, phone, money_balance FROM users ORDER BY id")


def accounts():
    return rows("SELECT id, login, full_name, phone FROM employees WHERE role='admin' AND is_active ORDER BY id")


def report(start, end):
    revenue = rows("""
        SELECT h.name, coalesce(sum(CASE p.operation_type WHEN 'refund' THEN -p.amount
                    WHEN 'session_payment' THEN p.amount END), 0) AS value
        FROM halls h LEFT JOIN computers c ON c.hall_id=h.id
        LEFT JOIN sessions s ON s.computer_id=c.id
        LEFT JOIN payments p ON p.session_id=s.id AND p.created_at >= %s AND p.created_at < %s
        GROUP BY h.id ORDER BY h.id
    """, (start, end))
    visits = rows("""
        SELECT count(DISTINCT user_id) AS guests,
               coalesce(sum(extract(epoch FROM least(coalesce(actual_end_time, now()), %s)
                      - greatest(start_time, %s))),0) AS seconds
        FROM sessions WHERE start_time < %s AND coalesce(actual_end_time,now()) > %s
    """, (end, start, end, start))[0]
    funds = rows("""SELECT coalesce(sum(amount),0) AS value FROM payments
                    WHERE operation_type='top_up' AND created_at >= %s AND created_at < %s""", (start,end))
    return revenue, funds[0]["value"], visits


def halls():
    return rows("SELECT id,name FROM halls ORDER BY id")


def save_account(login, name, phone, digest, employee_id):
    phone = validate_contact(login, name, phone, staff=True)
    if employee_id is None:
        return rows('''INSERT INTO employees(login,full_name,phone,password_hash,role)
                       VALUES (%s,%s,%s,%s,'admin') RETURNING id''', (login,name,phone,digest))
    return rows('''UPDATE employees SET login=%s,full_name=%s,phone=%s,
                   password_hash=coalesce(%s,password_hash)
                   WHERE id=%s AND role='admin' RETURNING id''', (login,name,phone,digest,employee_id))


def save_guest(login, name, phone, guest_id):
    phone = validate_contact(login, name, phone, staff=False)
    if guest_id is None:
        return rows("INSERT INTO users(login,full_name,phone) VALUES (%s,%s,%s) RETURNING id",
                    (login,name,phone))
    return rows("UPDATE users SET login=%s,full_name=%s,phone=%s WHERE id=%s RETURNING id",
                (login,name,phone,guest_id))


def delete_guest(guest_id):
    return rows("DELETE FROM users WHERE id=%s RETURNING id", (guest_id,))
