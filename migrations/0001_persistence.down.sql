-- Guarded rollback for 0001_persistence.sql.
-- It refuses to remove any tenant or recorded evidence/audit data.

BEGIN;

DO $$
DECLARE
    has_data BOOLEAN;
BEGIN
    IF to_regnamespace('ucies') IS NULL THEN
        RETURN;
    END IF;
    EXECUTE 'SELECT EXISTS (SELECT 1 FROM ucies.tenants)'
        INTO has_data;
    IF has_data THEN
        RAISE EXCEPTION 'refusing rollback: tenant records exist; perform an authorized export/retention process first'
            USING ERRCODE = '55000';
    END IF;
    EXECUTE 'SELECT EXISTS (SELECT 1 FROM ucies.entity_records) OR '
            '(SELECT EXISTS (SELECT 1 FROM ucies.evidence_records)) OR '
            '(SELECT EXISTS (SELECT 1 FROM ucies.audit_records))'
        INTO has_data;
    IF has_data THEN
        RAISE EXCEPTION 'refusing rollback: persistence records exist; perform an authorized export/retention process first'
            USING ERRCODE = '55000';
    END IF;
    EXECUTE 'DROP TABLE ucies.audit_records';
    EXECUTE 'DROP TABLE ucies.evidence_records';
    EXECUTE 'DROP TABLE ucies.entity_records';
    EXECUTE 'DROP TABLE ucies.tenants';
    EXECUTE 'DROP FUNCTION ucies.reject_immutable_mutation()';
    EXECUTE 'DROP SCHEMA ucies';
END;
$$;

COMMIT;
