BEGIN;

CREATE TABLE halls (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE employees (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    phone VARCHAR(30),
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'manager')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(150),
    phone VARCHAR(30),
    money_balance NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (money_balance >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (full_name IS NOT NULL OR phone IS NOT NULL)
);

CREATE TABLE computers (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hall_id BIGINT NOT NULL REFERENCES halls(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    pc_number INTEGER NOT NULL UNIQUE CHECK (pc_number > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'free'
        CHECK (status IN ('free', 'busy', 'ended', 'blocked', 'maintenance')),
    description TEXT
);

CREATE TABLE tariffs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hall_id BIGINT NOT NULL REFERENCES halls(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    name VARCHAR(100) NOT NULL,
    tariff_type VARCHAR(20) NOT NULL
        CHECK (tariff_type IN ('hourly', 'package', 'night')),
    duration_minutes INTEGER,
    start_time TIME,
    end_time TIME,
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (hall_id, name),
    CHECK (
        (tariff_type = 'hourly'
            AND duration_minutes IS NULL
            AND start_time IS NULL
            AND end_time IS NULL)
        OR
        (tariff_type = 'package'
            AND duration_minutes IS NOT NULL
            AND duration_minutes > 0
            AND start_time IS NULL
            AND end_time IS NULL)
        OR
        (tariff_type = 'night'
            AND duration_minutes IS NOT NULL
            AND duration_minutes = 600
            AND start_time IS NOT NULL
            AND start_time = TIME '22:00'
            AND end_time IS NOT NULL
            AND end_time = TIME '08:00')
    )
);

CREATE TABLE IF NOT EXISTS reservations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    computer_id BIGINT NOT NULL REFERENCES computers(id),
    user_id BIGINT NOT NULL REFERENCES users(id),
    tariff_id BIGINT NOT NULL REFERENCES tariffs(id),
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL CHECK (ends_at > starts_at),
    minutes INTEGER NOT NULL CHECK (minutes > 0),
    unit_price NUMERIC(12,2) NOT NULL,
    cost NUMERIC(12,2) NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_reservations_pc_time ON reservations(computer_id, starts_at);

CREATE TABLE sessions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    computer_id BIGINT NOT NULL REFERENCES computers(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    user_id BIGINT REFERENCES users(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    tariff_id BIGINT REFERENCES tariffs(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    started_by BIGINT REFERENCES employees(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    start_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    planned_end_time TIMESTAMPTZ NOT NULL,
    actual_end_time TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'force_terminated')),
    planned_minutes INTEGER NOT NULL CHECK (planned_minutes > 0 AND planned_minutes % 60 = 0),
    tariff_price_at_start NUMERIC(12,2) NOT NULL CHECK (tariff_price_at_start >= 0),
    total_cost NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    CHECK (planned_end_time > start_time),
    CHECK (actual_end_time IS NULL OR actual_end_time >= start_time),
    CHECK (
        (status = 'active' AND actual_end_time IS NULL)
        OR (status <> 'active' AND actual_end_time IS NOT NULL)
    )
);

CREATE UNIQUE INDEX uq_sessions_one_active_per_computer
    ON sessions (computer_id) WHERE status = 'active';
CREATE INDEX ix_sessions_start_time ON sessions (start_time);
CREATE INDEX ix_sessions_user_id ON sessions (user_id);

CREATE TABLE payments (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    session_id BIGINT REFERENCES sessions(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    employee_id BIGINT REFERENCES employees(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    operation_type VARCHAR(30) NOT NULL
        CHECK (operation_type IN ('top_up', 'session_payment', 'refund', 'balance_adjustment')),
    payment_method VARCHAR(20) NOT NULL
        CHECK (payment_method IN ('cash', 'card', 'money_balance', 'system')),
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    comment TEXT,
    CHECK (operation_type <> 'top_up' OR user_id IS NOT NULL),
    CHECK (payment_method <> 'money_balance' OR user_id IS NOT NULL)
);
CREATE INDEX ix_payments_created_at ON payments (created_at);
CREATE INDEX ix_payments_user_id ON payments (user_id);

CREATE TABLE operation_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id BIGINT REFERENCES employees(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    client_id BIGINT REFERENCES users(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    action VARCHAR(200) NOT NULL,
    computer_id BIGINT REFERENCES computers(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    session_id BIGINT REFERENCES sessions(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    payment_id BIGINT REFERENCES payments(id) ON UPDATE RESTRICT ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_operation_history_created_at ON operation_history (created_at DESC);
CREATE INDEX ix_operation_history_employee_id ON operation_history (employee_id);
CREATE INDEX ix_operation_history_client_id ON operation_history (client_id);
CREATE INDEX ix_operation_history_computer_id ON operation_history (computer_id);
CREATE INDEX ix_operation_history_session_id ON operation_history (session_id);
CREATE INDEX ix_operation_history_payment_id ON operation_history (payment_id);

CREATE VIEW v_operation_history AS
SELECT
    oh.id,
    u.login AS client_login,
    oh.action,
    c.pc_number,
    p.amount,
    oh.created_at
FROM operation_history AS oh
LEFT JOIN users AS u ON u.id = oh.client_id
LEFT JOIN computers AS c ON c.id = oh.computer_id
LEFT JOIN payments AS p ON p.id = oh.payment_id;

COMMIT;
