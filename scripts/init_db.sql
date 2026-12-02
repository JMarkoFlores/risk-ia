-- RiskIA PostgreSQL Initialization Script
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Log database initialization
DO $$
BEGIN
    RAISE NOTICE 'RiskIA database initialized successfully.';
END $$;
