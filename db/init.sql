-- Runs ONCE, the first time Postgres starts with an empty data volume.
CREATE TABLE IF NOT EXISTS links (
    id          BIGSERIAL    PRIMARY KEY,           -- internal only, never shown to users
    code        VARCHAR(7)   NOT NULL UNIQUE,       -- UNIQUE catches random-code collisions
    long_url    TEXT         NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);