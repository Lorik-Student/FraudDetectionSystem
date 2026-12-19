ALTER TABLE transactions
    DROP CONSTRAINT transactions_amount_positive,
    ADD CONSTRAINT transactions_amount_nonnegative CHECK (amount >= 0);
