CREATE ROLE fraud_app LOGIN PASSWORD '${app_password}';

GRANT CONNECT ON DATABASE ${flyway:database} TO fraud_app;
GRANT USAGE ON SCHEMA public TO fraud_app;

GRANT SELECT, INSERT, UPDATE, DELETE ON users TO fraud_app;
GRANT SELECT, INSERT ON transactions TO fraud_app;

GRANT USAGE, SELECT ON SEQUENCE users_id_seq, transactions_id_seq TO fraud_app;
