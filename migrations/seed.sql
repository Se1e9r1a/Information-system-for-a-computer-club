BEGIN;

INSERT INTO halls (name, description) VALUES
    ('Basic', 'Основной зал'),
    ('VIP', 'VIP-зал'),
    ('VIP+', 'Зал VIP+')
ON CONFLICT (name) DO NOTHING;

INSERT INTO computers (hall_id, pc_number)
SELECT h.id, pc.pc_number
FROM halls AS h
CROSS JOIN LATERAL generate_series(
    CASE h.name WHEN 'Basic' THEN 1 WHEN 'VIP' THEN 11 WHEN 'VIP+' THEN 17 END,
    CASE h.name WHEN 'Basic' THEN 10 WHEN 'VIP' THEN 16 WHEN 'VIP+' THEN 21 END
) AS pc(pc_number)
WHERE h.name IN ('Basic', 'VIP', 'VIP+')
ON CONFLICT (pc_number) DO NOTHING;

INSERT INTO tariffs
    (hall_id, name, tariff_type, duration_minutes, start_time, end_time, price, is_active)
SELECT h.id, t.name, t.tariff_type, t.duration_minutes, t.start_time, t.end_time, 0, FALSE
FROM halls AS h
CROSS JOIN (VALUES
    ('1 час', 'hourly', NULL::INTEGER, NULL::TIME, NULL::TIME),
    ('3 часа', 'package', 180, NULL::TIME, NULL::TIME),
    ('5 часов', 'package', 300, NULL::TIME, NULL::TIME),
    ('Ночь 22:00–08:00', 'night', 600, TIME '22:00', TIME '08:00')
) AS t(name, tariff_type, duration_minutes, start_time, end_time)
WHERE h.name IN ('Basic', 'VIP', 'VIP+')
ON CONFLICT (hall_id, name) DO NOTHING;

COMMIT;
