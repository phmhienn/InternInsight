-- An accepted upload is itself a durable work item until verification commits.
ALTER TABLE uploads
  ADD COLUMN accepted_at timestamptz,
  ADD COLUMN retry_at timestamptz,
  ADD COLUMN revision_id uuid,
  ADD COLUMN profile_id uuid REFERENCES analysis_profiles,
  ADD COLUMN qc_run_id uuid REFERENCES processing_runs,
  ADD COLUMN cleaned_at timestamptz,
  ADD COLUMN reference_json jsonb,
  ADD FOREIGN KEY(session_id,revision_id) REFERENCES session_revisions(session_id,id);
CREATE INDEX upload_queue ON uploads(accepted_at) WHERE status='COMPLETING';
CREATE INDEX upload_cleanup ON uploads(expires_at) WHERE cleaned_at IS NULL;
CREATE INDEX upload_owner ON uploads(uploader_id,session_id,status);
CREATE INDEX session_files ON file_objects(session_id,created_at);
