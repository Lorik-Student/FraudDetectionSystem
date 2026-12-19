DROP INDEX transactions_transaction_time_idx;

CREATE INDEX transactions_listing_idx
    ON transactions (
        transaction_time DESC NULLS LAST,
        relative_time_seconds DESC NULLS LAST,
        id DESC
    ) INCLUDE (event_id, actual_is_fraud);

CREATE INDEX transactions_fraud_listing_idx
    ON transactions (
        transaction_time DESC NULLS LAST,
        relative_time_seconds DESC NULLS LAST,
        id DESC
    ) WHERE actual_is_fraud IS TRUE;
