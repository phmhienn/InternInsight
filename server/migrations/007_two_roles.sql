-- Author identities and historical links must survive the end of delegated access.
UPDATE auth_sessions SET revoked_at=clock_timestamp()
 WHERE revoked_at IS NULL AND user_id IN (SELECT id FROM users WHERE role='STAFF');
UPDATE staff_assignments SET revoked_at=clock_timestamp() WHERE revoked_at IS NULL;
UPDATE users SET active=false, version=version+1 WHERE role='STAFF' AND active;
ALTER TABLE users ADD CONSTRAINT supported_active_role
 CHECK (role IN ('ADMIN','PARTICIPANT') OR NOT active);
ALTER TABLE staff_assignments ADD CONSTRAINT retired_grants CHECK(revoked_at IS NOT NULL);
