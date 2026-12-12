-- Пароль всех трёх учебных аккаунтов: DemoClub2026
BEGIN;

INSERT INTO halls (name, description) VALUES
    ('Basic', 'Стандартный зал'), ('VIP', 'Зал повышенного комфорта'), ('VIP+', 'Премиальный зал');

INSERT INTO employees (login, full_name, role, phone, password_hash)
SELECT login, full_name, role, phone,
       '$2b$12$VmGMJZzFbjQDTGlxXIr2vuFeWgd2QWXeHY6p3eU8lr9Nu4MoXY0U.'
FROM (VALUES
    ('manager', 'Шихов Савелий', 'manager', '+7 (924) 643-12-21'),
    ('admin1', 'Александр Белоусов', 'admin', '+7 (913) 285-65-34'),
    ('admin2', 'Мария Белкова', 'admin', '+7 (912) 026-31-56')
) AS staff(login, full_name, role, phone);

INSERT INTO computers (hall_id, pc_number, status, description)
SELECT h.id, pc.number, pc.status, pc.description
FROM (VALUES
    ('Basic', 1, 'free', 'Игровое место'),
    ('Basic', 2, 'blocked', 'Отключён администратором'),
    ('Basic', 3, 'free', 'Игровое место'),
    ('Basic', 4, 'maintenance', 'Замена клавиатуры'),
    ('Basic', 5, 'free', 'Игровое место'),
    ('Basic', 6, 'free', 'Игровое место'),
    ('Basic', 7, 'free', 'Игровое место'),
    ('Basic', 8, 'free', 'Место рядом с проходом'),
    ('Basic', 9, 'free', 'Игровое место'),
    ('Basic', 10, 'free', 'Игровое место'),
    ('VIP', 11, 'busy', 'Монитор 144 Гц'),
    ('VIP', 12, 'free', 'Игровое место'),
    ('VIP', 13, 'free', 'Игровое место'),
    ('VIP', 14, 'free', 'Игровое место'),
    ('VIP', 15, 'free', 'Игровое место'),
    ('VIP', 16, 'free', 'Игровое место'),
    ('VIP+', 17, 'ended', 'Монитор 240 Гц'),
    ('VIP+', 18, 'free', 'Игровое место'),
    ('VIP+', 19, 'free', 'Игровое место'),
    ('VIP+', 20, 'free', 'Широкоформатный монитор'),
    ('VIP+', 21, 'free', 'Игровое место')
) AS pc(hall, number, status, description)
JOIN halls h ON h.name = pc.hall;

INSERT INTO tariffs (hall_id, name, tariff_type, duration_minutes, start_time, end_time, price, is_active)
SELECT h.id, t.name, t.kind, t.minutes, t.opens, t.closes, t.price, TRUE
FROM (VALUES
    ('Basic', '1 час', 'hourly', NULL, NULL, NULL, 100),
    ('Basic', '3 часа', 'package', 180, NULL, NULL, 270),
    ('Basic', '5 часов', 'package', 300, NULL, NULL, 400),
    ('Basic', 'Ночь 22:00–08:00', 'night', 600, TIME '22:00', TIME '08:00', 550),
    ('VIP', '1 час', 'hourly', NULL, NULL, NULL, 150),
    ('VIP', '3 часа', 'package', 180, NULL, NULL, 390),
    ('VIP', '5 часов', 'package', 300, NULL, NULL, 600),
    ('VIP', 'Ночь 22:00–08:00', 'night', 600, TIME '22:00', TIME '08:00', 790),
    ('VIP+', '1 час', 'hourly', NULL, NULL, NULL, 200),
    ('VIP+', '3 часа', 'package', 180, NULL, NULL, 510),
    ('VIP+', '5 часов', 'package', 300, NULL, NULL, 780),
    ('VIP+', 'Ночь 22:00–08:00', 'night', 600, TIME '22:00', TIME '08:00', 990)
) AS t(hall, name, kind, minutes, opens, closes, price)
JOIN halls h ON h.name = t.hall;

INSERT INTO users (login, full_name, phone) VALUES
    ('alina', 'Алина Ветрова', '+7 (994) 111-02-11'),
    ('max.k', 'Максим Котов', '+7 (987) 621-02-14'),
    ('sonya', 'Софья Лебедева', '+7 (987) 364-02-23'),
    ('timur', 'Тимур Асадов', '+7 (912) 468-02-27'),
    ('ksenia', 'Ксения Орлова', '+7 (912) 433-02-34'),
    ('nikita', 'Никита Романов', '+7 (943) 120-02-41'),
    ('vera', 'Вера Самойлова', '+7 (824) 000-62-53'),
    ('lev', 'Лев Громов', '+7 (932) 734-02-66'),
    ('dasha', 'Дарья Мельник', '+7 (623) 285-12-79'),
    ('roman', 'Роман Беляев', '+7 (735) 284-12-85');

WITH topups AS (
    INSERT INTO payments (user_id, employee_id, operation_type, payment_method, amount, created_at)
    SELECT u.id, e.id, 'top_up', x.method, x.amount, now() - x.ago
    FROM (VALUES
        ('alina', 'admin1', 'cash', 700, INTERVAL '22 hours'),
        ('max.k', 'admin1', 'card', 550, INTERVAL '20 hours'),
        ('sonya', 'admin1', 'card', 1000, INTERVAL '19 hours'),
        ('timur', 'admin1', 'cash', 850, INTERVAL '18 hours'),
        ('ksenia', 'admin1', 'card', 1500, INTERVAL '16 hours'),
        ('nikita', 'admin2', 'card', 400, INTERVAL '14 hours'),
        ('vera', 'admin2', 'cash', 660, INTERVAL '12 hours'),
        ('lev', 'admin2', 'card', 1200, INTERVAL '10 hours'),
        ('dasha', 'admin2', 'card', 920, INTERVAL '9 hours'),
        ('roman', 'admin2', 'cash', 760, INTERVAL '8 hours')
    ) AS x(login, employee, method, amount, ago)
    JOIN users u ON u.login = x.login
    JOIN employees e ON e.login = x.employee
    RETURNING *
)
INSERT INTO operation_history (employee_id, client_id, payment_id, action, created_at)
SELECT employee_id, user_id, id, 'Пополнение баланса', created_at FROM topups;

WITH visits AS (
    INSERT INTO sessions (computer_id, user_id, tariff_id, started_by, start_time,
                          planned_end_time, actual_end_time, status, planned_minutes,
                          tariff_price_at_start, total_cost)
    SELECT c.id, u.id, t.id, e.id, now() - x.ago,
           now() - x.ago + make_interval(mins => COALESCE(t.duration_minutes, 60)),
           CASE WHEN x.status <> 'active' THEN now() - x.ago + x.played END,
           x.status, COALESCE(t.duration_minutes, 60), t.price, t.price
    FROM (VALUES
        (1, 'alina', '1 час', 'admin1', INTERVAL '420 minutes', INTERVAL '60 minutes', 'completed'),
        (3, 'max.k', '3 часа', 'admin2', INTERVAL '400 minutes', INTERVAL '180 minutes', 'completed'),
        (6, 'sonya', '1 час', 'admin1', INTERVAL '380 minutes', INTERVAL '60 minutes', 'completed'),
        (9, 'timur', '5 часов', 'admin2', INTERVAL '360 minutes', INTERVAL '300 minutes', 'completed'),
        (11, 'ksenia', '3 часа', 'admin1', INTERVAL '15 minutes', INTERVAL '0 minutes', 'active'),
        (13, 'nikita', '1 час', 'admin2', INTERVAL '320 minutes', INTERVAL '38 minutes', 'force_terminated'),
        (16, 'vera', '5 часов', 'admin1', INTERVAL '350 minutes', INTERVAL '300 minutes', 'completed'),
        (17, 'lev', '1 час', 'admin2', INTERVAL '240 minutes', INTERVAL '60 minutes', 'completed'),
        (19, 'dasha', '3 часа', 'admin1', INTERVAL '220 minutes', INTERVAL '180 minutes', 'completed'),
        (21, 'roman', '5 часов', 'admin2', INTERVAL '370 minutes', INTERVAL '300 minutes', 'completed')
    ) AS x(pc, login, tariff, employee, ago, played, status)
    JOIN computers c ON c.pc_number = x.pc
    JOIN tariffs t ON t.hall_id = c.hall_id AND t.name = x.tariff
    JOIN users u ON u.login = x.login
    JOIN employees e ON e.login = x.employee
    RETURNING *
), purchases AS (
    INSERT INTO payments (user_id, session_id, employee_id, operation_type, payment_method, amount, created_at)
    SELECT v.user_id, v.id, v.started_by, 'session_payment', x.method, v.total_cost, v.start_time
    FROM visits v
    JOIN users u ON u.id = v.user_id
    JOIN (VALUES
        ('alina', 'money_balance'),
        ('max.k', 'card'),
        ('sonya', 'money_balance'),
        ('timur', 'cash'),
        ('ksenia', 'money_balance'),
        ('nikita', 'card'),
        ('vera', 'cash'),
        ('lev', 'money_balance'),
        ('dasha', 'card'),
        ('roman', 'card')
    ) AS x(login, method) ON x.login = u.login
    RETURNING *
)
INSERT INTO operation_history (employee_id, client_id, computer_id, session_id, payment_id, action, created_at)
SELECT p.employee_id, p.user_id, v.computer_id, v.id, p.id, 'Покупка сеанса', p.created_at
FROM purchases p JOIN visits v ON v.id = p.session_id;

UPDATE users u
SET money_balance = (
    SELECT COALESCE(SUM(CASE WHEN p.operation_type = 'top_up' THEN p.amount
                    WHEN p.payment_method = 'money_balance' THEN -p.amount
                    ELSE 0 END), 0)
    FROM payments p WHERE p.user_id = u.id
);

COMMIT;
