-- Authentication accounts. Idempotent: safe to run on an existing database.
-- Passwords are stored as bcrypt hashes, never in clear text.

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(30) NOT NULL UNIQUE,
    password_hash TEXT        NOT NULL,
    role          VARCHAR(20) NOT NULL DEFAULT 'customer'
                  CHECK (role IN ('admin', 'customer')),
    customer_id   INTEGER REFERENCES customers(id)  -- links a login to a customer
);
