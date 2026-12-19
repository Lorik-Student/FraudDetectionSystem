ALTER TABLE transactions
    ADD COLUMN submitted_by_user_id UUID,
    ADD CONSTRAINT transactions_submitted_by_user_fk
        FOREIGN KEY (submitted_by_user_id)
        REFERENCES users (uuid)
        ON DELETE SET NULL;
