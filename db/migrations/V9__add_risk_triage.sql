ALTER TABLE users
    ADD COLUMN role TEXT NOT NULL DEFAULT 'analyst',
    ADD CONSTRAINT users_role_valid CHECK (role IN ('analyst', 'admin'));

ALTER TABLE transactions
    ADD COLUMN card_id TEXT,
    ADD COLUMN fraud_score DOUBLE PRECISION,
    ADD COLUMN decision TEXT,
    ADD COLUMN decision_reason TEXT,
    ADD COLUMN merchant_category TEXT,
    ADD COLUMN country_code CHAR(2),
    ADD COLUMN alert_review TEXT,
    ADD COLUMN alert_reviewed_by UUID,
    ADD COLUMN alert_reviewed_at TIMESTAMPTZ,
    ADD CONSTRAINT transactions_card_token_format
        CHECK (card_id IS NULL OR card_id ~ '^card_[a-f0-9]{64}$'),
    ADD CONSTRAINT transactions_fraud_score_range
        CHECK (fraud_score IS NULL OR (fraud_score >= 0 AND fraud_score <= 1)),
    ADD CONSTRAINT transactions_decision_valid
        CHECK (decision IS NULL OR decision IN ('approve', 'review', 'block')),
    ADD CONSTRAINT transactions_alert_review_valid
        CHECK (alert_review IS NULL OR alert_review IN ('confirmed_fraud', 'false_positive')),
    ADD CONSTRAINT transactions_alert_reviewer_fk
        FOREIGN KEY (alert_reviewed_by) REFERENCES users (uuid) ON DELETE SET NULL,
    ADD CONSTRAINT transactions_alert_review_fields
        CHECK ((alert_review IS NULL AND alert_reviewed_by IS NULL AND alert_reviewed_at IS NULL)
            OR (alert_review IS NOT NULL AND alert_reviewed_at IS NOT NULL));

CREATE TABLE card_blocklist (
    id BIGSERIAL PRIMARY KEY,
    card_id TEXT NOT NULL,
    report_reason TEXT NOT NULL CHECK (report_reason IN ('stolen', 'lost', 'compromised')),
    report_note TEXT,
    reported_by_user_id UUID NOT NULL REFERENCES users (uuid) ON DELETE RESTRICT,
    reported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_by_user_id UUID REFERENCES users (uuid) ON DELETE SET NULL,
    resolved_at TIMESTAMPTZ,
    CHECK (card_id ~ '^card_[a-f0-9]{64}$'),
    CHECK ((resolved_by_user_id IS NULL AND resolved_at IS NULL)
        OR (resolved_at IS NOT NULL))
);

CREATE UNIQUE INDEX card_blocklist_one_active_report_idx
    ON card_blocklist (card_id) WHERE resolved_at IS NULL;

CREATE TABLE risk_thresholds (
    id SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    review_threshold DOUBLE PRECISION NOT NULL
        CHECK (review_threshold >= 0 AND review_threshold < 1),
    block_threshold DOUBLE PRECISION NOT NULL
        CHECK (block_threshold > 0 AND block_threshold <= 1),
    updated_by_user_id UUID REFERENCES users (uuid) ON DELETE SET NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (review_threshold < block_threshold)
);

INSERT INTO risk_thresholds (id, review_threshold, block_threshold)
VALUES (1, 0.5, 0.9999447707576621);

CREATE INDEX transactions_card_id_idx ON transactions (card_id) WHERE card_id IS NOT NULL;
CREATE INDEX transactions_decision_time_idx
    ON transactions (decision, transaction_time DESC) WHERE decision IS NOT NULL;

GRANT SELECT, INSERT, UPDATE, DELETE ON card_blocklist TO fraud_app;
GRANT USAGE, SELECT ON SEQUENCE card_blocklist_id_seq TO fraud_app;
GRANT SELECT, INSERT, UPDATE ON risk_thresholds TO fraud_app;
GRANT UPDATE (
    card_id,
    fraud_score,
    decision,
    decision_reason,
    merchant_category,
    country_code,
    alert_review,
    alert_reviewed_by,
    alert_reviewed_at
) ON transactions TO fraud_app;
GRANT UPDATE (role) ON users TO fraud_app;
