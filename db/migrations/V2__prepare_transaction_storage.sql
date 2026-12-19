ALTER TABLE transactions
    ADD COLUMN event_id UUID,
    ADD COLUMN account_id TEXT,
    ADD COLUMN transaction_time TIMESTAMPTZ;

UPDATE transactions
SET event_id = gen_random_uuid(),
    account_id = 'legacy',
    transaction_time = COALESCE(created_at, timezone('UTC', NOW())) AT TIME ZONE 'UTC';

ALTER TABLE transactions
    ALTER COLUMN event_id SET NOT NULL,
    ALTER COLUMN account_id SET NOT NULL,
    ALTER COLUMN transaction_time SET NOT NULL,
    ALTER COLUMN is_fraud DROP DEFAULT,
    ALTER COLUMN is_fraud DROP NOT NULL,
    ADD CONSTRAINT transactions_amount_positive CHECK (amount > 0),
    ADD CONSTRAINT transactions_event_id_unique UNIQUE (event_id);

CREATE INDEX transactions_transaction_time_idx ON transactions (transaction_time);
