ALTER TABLE reviews ADD COLUMN session_version positive_int;
ALTER TABLE result_selections ADD COLUMN session_version positive_int;
-- A selection is valid from the immutable event until the next choice,
-- review change or input change. Reverting a CSV never revives a decision.
CREATE TABLE selection_periods (
    selection_id uuid PRIMARY KEY REFERENCES result_selections,
    session_id uuid NOT NULL REFERENCES sessions,
    review_id uuid NOT NULL REFERENCES reviews,
    ended_at timestamptz
);
CREATE UNIQUE INDEX active_choice ON selection_periods(session_id) WHERE ended_at IS NULL;
CREATE INDEX choice_history ON selection_periods(session_id,ended_at);
CREATE FUNCTION retire_choice() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE selection_periods SET ended_at=clock_timestamp()
    WHERE session_id=NEW.id AND ended_at IS NULL;
  RETURN NEW;
END $$;
CREATE TRIGGER retire_after_input AFTER UPDATE OF selected_dataset_id,current_revision_id,archived_at,quarantined_at ON sessions
  FOR EACH ROW WHEN (OLD.selected_dataset_id IS DISTINCT FROM NEW.selected_dataset_id OR
      OLD.current_revision_id<>NEW.current_revision_id OR OLD.archived_at IS DISTINCT FROM NEW.archived_at OR
      OLD.quarantined_at IS DISTINCT FROM NEW.quarantined_at)
  EXECUTE FUNCTION retire_choice();

CREATE VIEW current_choices AS
  SELECT x.session_id,x.run_id,x.id AS selection_id,period.review_id,x.created_at
  FROM selection_periods period JOIN result_selections x ON x.id=period.selection_id AND x.session_id=period.session_id
  JOIN reviews v ON v.id=period.review_id AND v.run_id=x.run_id AND v.decision='ACCEPTED'
  JOIN processing_runs r ON r.id=x.run_id AND r.status='SUCCEEDED'
  JOIN sessions s ON s.id=x.session_id AND s.current_revision_id=r.session_revision_id AND s.selected_dataset_id=r.dataset_id
  WHERE period.ended_at IS NULL AND s.archived_at IS NULL AND s.quarantined_at IS NULL;
CREATE INDEX exported_inputs ON export_run_inputs(analysis_run_id);
ALTER TABLE export_requests ADD COLUMN snapshot_at timestamptz NOT NULL DEFAULT clock_timestamp();
CREATE INDEX latest_exports ON export_requests(requested_by,snapshot_at DESC);
ALTER TABLE studies ADD COLUMN policy_version positive_int NOT NULL DEFAULT 1;
ALTER TABLE processing_runs ADD COLUMN auto_analyze boolean NOT NULL DEFAULT true;
