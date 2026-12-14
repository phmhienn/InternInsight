ALTER TABLE processing_runs ADD COLUMN attempt_limit positive_int NOT NULL DEFAULT 3;
CREATE INDEX runs_by_input ON processing_runs(dataset_id,session_revision_id,kind,created_at DESC);
CREATE INDEX runs_by_session ON processing_runs(session_id,created_at DESC);
CREATE TRIGGER immutable_signal BEFORE UPDATE OR DELETE ON result_artifacts
    FOR EACH ROW EXECUTE FUNCTION freeze_record();
