ALTER TABLE transactions
    ALTER COLUMN account_id DROP NOT NULL,
    ALTER COLUMN merchant DROP NOT NULL,
    ALTER COLUMN transaction_time DROP NOT NULL,
    ADD COLUMN relative_time_seconds DOUBLE PRECISION,
    ADD COLUMN features JSONB,
    ADD COLUMN actual_is_fraud BOOLEAN,
    ADD CONSTRAINT transactions_relative_time_nonnegative
        CHECK (relative_time_seconds IS NULL OR relative_time_seconds >= 0);
