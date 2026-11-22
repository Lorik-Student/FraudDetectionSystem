CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    amount NUMERIC(12,2) NOT NULL,
    merchant TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    is_fraud BOOLEAN DEFAULT FALSE
);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    uuid UUID DEFAULT gen_random_uuid() UNIQUE NOT NULL,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE VIEW customers AS 
SELECT  u.id,
        u.uuid,
        u.username AS name,
        u.email,
        u.created_at
FROM users u;