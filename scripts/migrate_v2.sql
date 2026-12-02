-- RiskIA Database Migration v2: Catalogs CRUD, AI Assessment & Extended Validation
-- Safe and Idempotent: Never drops tables or loses data

-- 1. Threat enhancements
ALTER TABLE threats ADD COLUMN IF NOT EXISTS identification_source VARCHAR(150) DEFAULT 'Interna / Identificación Operativa';
ALTER TABLE threats ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE threats ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW();
CREATE INDEX IF NOT EXISTS ix_threats_is_active ON threats(is_active);

-- 2. Vulnerability enhancements
ALTER TABLE vulnerabilities ADD COLUMN IF NOT EXISTS asset_id VARCHAR(36) REFERENCES assets(id) ON DELETE SET NULL;
ALTER TABLE vulnerabilities ADD COLUMN IF NOT EXISTS cve_cwe_reference VARCHAR(100);
ALTER TABLE vulnerabilities ADD COLUMN IF NOT EXISTS identification_source VARCHAR(150) DEFAULT 'Escaneo de Vulnerabilidades / CISA';
ALTER TABLE vulnerabilities ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE vulnerabilities ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW();
CREATE INDEX IF NOT EXISTS ix_vulnerabilities_is_active ON vulnerabilities(is_active);
CREATE INDEX IF NOT EXISTS ix_vulnerabilities_asset_id ON vulnerabilities(asset_id);

-- 3. Existing Controls enhancements
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS objective TEXT;
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS normative_reference VARCHAR(150);
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS responsible VARCHAR(150);
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS is_custom BOOLEAN DEFAULT FALSE;
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW();
ALTER TABLE existing_controls ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW();
CREATE INDEX IF NOT EXISTS ix_existing_controls_is_active ON existing_controls(is_active);
CREATE INDEX IF NOT EXISTS ix_existing_controls_is_custom ON existing_controls(is_custom);

-- 4. Risk Assessments enhancements
ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS inference_status VARCHAR(50) DEFAULT 'Completado';
ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS validation_status VARCHAR(50) DEFAULT 'PENDIENTE';
ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS execution_id VARCHAR(36);
ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS review_started_at TIMESTAMP WITHOUT TIME ZONE;
ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS reviewer_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS ix_risk_assessments_validation_status ON risk_assessments(validation_status);
CREATE INDEX IF NOT EXISTS ix_risk_assessments_inference_status ON risk_assessments(inference_status);

-- 5. AI Assessments enhancements
ALTER TABLE ai_assessments ADD COLUMN IF NOT EXISTS inference_status VARCHAR(50) DEFAULT 'Completado';
ALTER TABLE ai_assessments ADD COLUMN IF NOT EXISTS provider_type VARCHAR(50) DEFAULT 'mock';
ALTER TABLE ai_assessments ADD COLUMN IF NOT EXISTS execution_id VARCHAR(36);
ALTER TABLE ai_assessments ADD COLUMN IF NOT EXISTS is_demo_mode BOOLEAN DEFAULT FALSE;

-- 6. Human Validations enhancements
ALTER TABLE human_validations ADD COLUMN IF NOT EXISTS suggested_treatment VARCHAR(50);
ALTER TABLE human_validations ADD COLUMN IF NOT EXISTS rejection_reason TEXT;

-- 7. n8n Events Table
CREATE TABLE IF NOT EXISTS n8n_events (
    id VARCHAR(36) PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    payload_json JSON NOT NULL,
    status VARCHAR(30) DEFAULT 'PENDING',
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    delivered_at TIMESTAMP WITHOUT TIME ZONE
);
CREATE INDEX IF NOT EXISTS ix_n8n_events_event_type ON n8n_events(event_type);
CREATE INDEX IF NOT EXISTS ix_n8n_events_status ON n8n_events(status);
CREATE INDEX IF NOT EXISTS ix_n8n_events_created_at ON n8n_events(created_at);

-- 8. Backfill / sync existing validation status from decisions
UPDATE human_validations SET decision = 'APROBADA' WHERE decision = 'Aceptada';
UPDATE human_validations SET decision = 'MODIFICADA_Y_APROBADA' WHERE decision = 'Modificada';
UPDATE human_validations SET decision = 'RECHAZADA' WHERE decision = 'Rechazada';
UPDATE human_validations SET decision = 'REEVALUACION_SOLICITADA' WHERE decision = 'Re-evaluación';

UPDATE risk_assessments ra
SET validation_status = hv.decision
FROM human_validations hv
WHERE hv.assessment_id = ra.id;

UPDATE risk_assessments
SET validation_status = 'PENDIENTE'
WHERE validation_status IS NULL;

UPDATE risk_assessments
SET inference_status = 'Completado'
WHERE inference_status IS NULL;

UPDATE threats SET is_active = TRUE WHERE is_active IS NULL;
UPDATE vulnerabilities SET is_active = TRUE WHERE is_active IS NULL;
UPDATE existing_controls SET is_active = TRUE WHERE is_active IS NULL;
UPDATE existing_controls SET is_custom = FALSE WHERE is_custom IS NULL;
