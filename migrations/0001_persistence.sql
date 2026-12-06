-- P14-05A PostgreSQL persistence foundation.
-- Apply with a migration-owner role, never the product runtime role.

BEGIN;

CREATE SCHEMA ucies;

CREATE TABLE ucies.tenants (
    tenant_id UUID PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT statement_timestamp()
);

CREATE TABLE ucies.entity_records (
    tenant_id UUID NOT NULL REFERENCES ucies.tenants (tenant_id) ON DELETE RESTRICT,
    record_id TEXT NOT NULL CHECK (record_id ~ '^(AIT|KNO)-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'),
    revision BIGINT NOT NULL CHECK (revision > 0),
    previous_digest CHAR(64),
    payload_digest CHAR(64) NOT NULL CHECK (payload_digest ~ '^[0-9a-f]{64}$'),
    payload_ciphertext BYTEA NOT NULL CHECK (octet_length(payload_ciphertext) > 0),
    key_reference TEXT NOT NULL CHECK (length(btrim(key_reference)) > 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT statement_timestamp(),
    PRIMARY KEY (tenant_id, record_id, revision),
    CHECK ((revision = 1 AND previous_digest IS NULL) OR
           (revision > 1 AND previous_digest ~ '^[0-9a-f]{64}$'))
);

CREATE TABLE ucies.evidence_records (
    tenant_id UUID NOT NULL REFERENCES ucies.tenants (tenant_id) ON DELETE RESTRICT,
    record_id TEXT NOT NULL CHECK (record_id ~ '^EV-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'),
    revision BIGINT NOT NULL CHECK (revision > 0),
    previous_digest CHAR(64),
    payload_digest CHAR(64) NOT NULL CHECK (payload_digest ~ '^[0-9a-f]{64}$'),
    payload_ciphertext BYTEA NOT NULL CHECK (octet_length(payload_ciphertext) > 0),
    key_reference TEXT NOT NULL CHECK (length(btrim(key_reference)) > 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT statement_timestamp(),
    PRIMARY KEY (tenant_id, record_id, revision),
    CHECK ((revision = 1 AND previous_digest IS NULL) OR
           (revision > 1 AND previous_digest ~ '^[0-9a-f]{64}$'))
);

CREATE TABLE ucies.audit_records (
    tenant_id UUID NOT NULL REFERENCES ucies.tenants (tenant_id) ON DELETE RESTRICT,
    record_id TEXT NOT NULL CHECK (record_id ~ '^AUD-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'),
    revision BIGINT NOT NULL CHECK (revision > 0),
    previous_digest CHAR(64),
    payload_digest CHAR(64) NOT NULL CHECK (payload_digest ~ '^[0-9a-f]{64}$'),
    payload_ciphertext BYTEA NOT NULL CHECK (octet_length(payload_ciphertext) > 0),
    key_reference TEXT NOT NULL CHECK (length(btrim(key_reference)) > 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT statement_timestamp(),
    PRIMARY KEY (tenant_id, record_id, revision),
    CHECK ((revision = 1 AND previous_digest IS NULL) OR
           (revision > 1 AND previous_digest ~ '^[0-9a-f]{64}$'))
);

CREATE INDEX entity_records_tenant_recorded_idx
    ON ucies.entity_records (tenant_id, recorded_at DESC);
CREATE INDEX evidence_records_tenant_recorded_idx
    ON ucies.evidence_records (tenant_id, recorded_at DESC);
CREATE INDEX audit_records_tenant_recorded_idx
    ON ucies.audit_records (tenant_id, recorded_at DESC);

ALTER TABLE ucies.tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE ucies.tenants FORCE ROW LEVEL SECURITY;
CREATE POLICY tenants_self_scope ON ucies.tenants
    USING (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID);

ALTER TABLE ucies.entity_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE ucies.entity_records FORCE ROW LEVEL SECURITY;
CREATE POLICY entity_records_tenant_scope ON ucies.entity_records
    USING (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID);

ALTER TABLE ucies.evidence_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE ucies.evidence_records FORCE ROW LEVEL SECURITY;
CREATE POLICY evidence_records_tenant_scope ON ucies.evidence_records
    USING (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID);

ALTER TABLE ucies.audit_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE ucies.audit_records FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_records_tenant_scope ON ucies.audit_records
    USING (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('ucies.tenant_id', true), '')::UUID);

CREATE FUNCTION ucies.reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION '% is append-only; % is not permitted', TG_TABLE_NAME, TG_OP
        USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER tenants_no_row_mutation
    BEFORE UPDATE OR DELETE ON ucies.tenants
    FOR EACH ROW EXECUTE FUNCTION ucies.reject_immutable_mutation();
CREATE TRIGGER tenants_no_truncate
    BEFORE TRUNCATE ON ucies.tenants
    FOR EACH STATEMENT EXECUTE FUNCTION ucies.reject_immutable_mutation();

CREATE TRIGGER entity_records_no_row_mutation
    BEFORE UPDATE OR DELETE ON ucies.entity_records
    FOR EACH ROW EXECUTE FUNCTION ucies.reject_immutable_mutation();
CREATE TRIGGER entity_records_no_truncate
    BEFORE TRUNCATE ON ucies.entity_records
    FOR EACH STATEMENT EXECUTE FUNCTION ucies.reject_immutable_mutation();

CREATE TRIGGER evidence_records_no_row_mutation
    BEFORE UPDATE OR DELETE ON ucies.evidence_records
    FOR EACH ROW EXECUTE FUNCTION ucies.reject_immutable_mutation();
CREATE TRIGGER evidence_records_no_truncate
    BEFORE TRUNCATE ON ucies.evidence_records
    FOR EACH STATEMENT EXECUTE FUNCTION ucies.reject_immutable_mutation();

CREATE TRIGGER audit_records_no_row_mutation
    BEFORE UPDATE OR DELETE ON ucies.audit_records
    FOR EACH ROW EXECUTE FUNCTION ucies.reject_immutable_mutation();
CREATE TRIGGER audit_records_no_truncate
    BEFORE TRUNCATE ON ucies.audit_records
    FOR EACH STATEMENT EXECUTE FUNCTION ucies.reject_immutable_mutation();

REVOKE UPDATE, DELETE, TRUNCATE ON
    ucies.entity_records, ucies.evidence_records, ucies.audit_records FROM PUBLIC;
REVOKE UPDATE, DELETE, TRUNCATE ON ucies.tenants FROM PUBLIC;

COMMENT ON SCHEMA ucies IS
    'UCIES persistence foundation; tenant provisioning and runtime role grants are deployment responsibilities.';
COMMENT ON TABLE ucies.entity_records IS
    'Encrypted append-only acquisition and knowledge snapshots. Runtime roles must not own tables or bypass RLS.';
COMMENT ON TABLE ucies.evidence_records IS
    'Encrypted append-only evidence snapshots; key provider and source authentication remain external integrations.';
COMMENT ON TABLE ucies.audit_records IS
    'Encrypted append-only audit snapshots; retention and export policy require authorized product decisions.';

COMMIT;
