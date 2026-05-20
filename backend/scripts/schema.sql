CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);

CREATE TABLE IF NOT EXISTS payment_methods (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    method_type VARCHAR(12) NOT NULL,
    alias VARCHAR(80) NOT NULL,
    institution VARCHAR(120) NOT NULL,
    currency VARCHAR(3) NOT NULL,
    identifier_encrypted VARCHAR(512) NOT NULL,
    identifier_fingerprint VARCHAR(64) NOT NULL,
    identifier_last4 VARCHAR(4) NOT NULL,
    card_brand VARCHAR(40),
    issuer_country VARCHAR(2),
    detected_institution VARCHAR(120),
    status VARCHAR(8) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    deactivated_at DATETIME,
    CONSTRAINT uq_payment_method_fingerprint UNIQUE (user_id, method_type, identifier_fingerprint),
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS ix_payment_methods_user_id ON payment_methods (user_id);
CREATE INDEX IF NOT EXISTS ix_payment_methods_user_status ON payment_methods (user_id, status);
CREATE INDEX IF NOT EXISTS ix_payment_methods_user_type ON payment_methods (user_id, method_type);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    action VARCHAR(80) NOT NULL,
    entity VARCHAR(80) NOT NULL,
    entity_id VARCHAR(80),
    ip_address VARCHAR(64),
    user_agent VARCHAR(255),
    metadata_json TEXT,
    created_at DATETIME NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS ix_audit_logs_user_id ON audit_logs (user_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_user_created_at ON audit_logs (user_id, created_at);
