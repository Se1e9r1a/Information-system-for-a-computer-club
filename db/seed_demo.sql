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

COMMIT;
