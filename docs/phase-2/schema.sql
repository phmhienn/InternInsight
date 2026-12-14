-- PostgreSQL 18. Design reference for an empty schema, not a deployment migration.
BEGIN;
CREATE DOMAIN positive_int AS integer CHECK (VALUE > 0);
CREATE DOMAIN sha256_hex AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE DOMAIN explanation AS varchar(500) CHECK (btrim(VALUE) <> '');
CREATE TYPE measurement AS ENUM ('FOCUS','SLEEP');
CREATE TYPE job_kind AS ENUM ('QC','ANALYSIS','EXPORT');
CREATE TYPE job_state AS ENUM ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELED');

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), username varchar(80) NOT NULL,
  email varchar(254), password_hash text NOT NULL,
  role text NOT NULL CHECK (role IN ('ADMIN','STAFF','PARTICIPANT')),
  active boolean NOT NULL DEFAULT true, must_change_password boolean NOT NULL DEFAULT true,
  version positive_int NOT NULL DEFAULT 1, CHECK (btrim(username)<>'')
);
CREATE UNIQUE INDEX users_name ON users (lower(btrim(username)));
CREATE UNIQUE INDEX users_email ON users (lower(btrim(email))) WHERE email IS NOT NULL;
CREATE TABLE participants (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), participant_code varchar(48) NOT NULL UNIQUE,
  linked_user_id uuid UNIQUE REFERENCES users, active boolean NOT NULL DEFAULT true,
  version positive_int NOT NULL DEFAULT 1
);
CREATE TABLE studies (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), code varchar(48) NOT NULL UNIQUE,
  name varchar(180) NOT NULL, description text, default_timezone varchar(64) NOT NULL,
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','RUNNING','CLOSED')),
  version positive_int NOT NULL DEFAULT 1
);
CREATE TABLE analysis_profiles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), code varchar(48) NOT NULL,
  version_no positive_int NOT NULL, version positive_int NOT NULL DEFAULT 1,
  state text NOT NULL DEFAULT 'DRAFT' CHECK (state IN ('DRAFT','PUBLISHED')),
  session_type measurement NOT NULL, schema_json jsonb NOT NULL, label_mapping_json jsonb,
  qc_policy_json jsonb NOT NULL, pipeline_name text NOT NULL, pipeline_version text NOT NULL,
  config_json jsonb NOT NULL, code_digest sha256_hex NOT NULL,
  UNIQUE (code, version_no), UNIQUE (id, session_type, state)
);
CREATE TABLE study_analysis_policies (
  study_id uuid REFERENCES studies, session_type measurement, default_profile_id uuid NOT NULL,
  profile_state text GENERATED ALWAYS AS ('PUBLISHED') STORED,
  auto_analyze boolean NOT NULL DEFAULT true, PRIMARY KEY (study_id, session_type),
  FOREIGN KEY (default_profile_id,session_type,profile_state)
    REFERENCES analysis_profiles (id,session_type,state)
);
CREATE TABLE study_participants (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), study_id uuid NOT NULL REFERENCES studies,
  participant_id uuid NOT NULL REFERENCES participants, active boolean NOT NULL DEFAULT true,
  schedule_version positive_int NOT NULL DEFAULT 1, UNIQUE (study_id,participant_id)
);
CREATE TABLE staff_assignments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), study_participant_id uuid NOT NULL REFERENCES study_participants,
  staff_user_id uuid NOT NULL REFERENCES users, can_upload boolean NOT NULL DEFAULT false,
  can_review boolean NOT NULL DEFAULT false, can_export boolean NOT NULL DEFAULT false,
  granted_at timestamptz NOT NULL DEFAULT now(), revoked_at timestamptz,
  CHECK (revoked_at IS NULL OR revoked_at >= granted_at)
);
CREATE UNIQUE INDEX one_active_grant ON staff_assignments(staff_user_id,study_participant_id) WHERE revoked_at IS NULL;
CREATE TABLE expected_sessions (
  study_participant_id uuid REFERENCES study_participants, experiment_date date, session_type measurement,
  expected_count positive_int NOT NULL, PRIMARY KEY(study_participant_id,experiment_date,session_type)
);
CREATE TABLE auth_sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users,
  hashed_token sha256_hex NOT NULL UNIQUE, expires_at timestamptz NOT NULL, revoked_at timestamptz
);
CREATE TABLE idempotency_records (
  user_id uuid REFERENCES users, route text, key varchar(128), request_hash sha256_hex NOT NULL,
  state text NOT NULL CHECK(state IN ('IN_PROGRESS','COMPLETED','FAILED')),
  resource_type text, resource_id uuid, expires_at timestamptz NOT NULL DEFAULT now()+interval '24 hours',
  PRIMARY KEY(user_id,route,key)
);
CREATE TABLE sessions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), study_participant_id uuid NOT NULL REFERENCES study_participants,
  session_code varchar(48) NOT NULL UNIQUE, session_type measurement NOT NULL,
  current_revision_id uuid NOT NULL, selected_dataset_id uuid, archived_at timestamptz,
  quarantined_at timestamptz, quarantine_reason explanation, version positive_int NOT NULL DEFAULT 1,
  CHECK ((quarantined_at IS NULL)=(quarantine_reason IS NULL)), UNIQUE(id,session_type)
);
CREATE TABLE session_revisions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid NOT NULL REFERENCES sessions,
  revision_no positive_int NOT NULL, experiment_date date NOT NULL, timezone varchar(64) NOT NULL,
  started_at timestamptz, ended_at timestamptz, device_model varchar(100), firmware varchar(100),
  sampling_rate_hz numeric(14,6) CHECK (sampling_rate_hz>0 AND sampling_rate_hz<'Infinity'::numeric),
  metadata_json jsonb NOT NULL, change_reason explanation NOT NULL, created_by uuid NOT NULL REFERENCES users,
  created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(session_id,revision_no), UNIQUE(session_id,id),
  CHECK (ended_at IS NULL OR (started_at IS NOT NULL AND ended_at>started_at))
);
ALTER TABLE sessions ADD FOREIGN KEY (id,current_revision_id) REFERENCES session_revisions(session_id,id)
  DEFERRABLE INITIALLY DEFERRED;
CREATE INDEX revision_date ON session_revisions(experiment_date,session_id);
CREATE TABLE file_objects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid REFERENCES sessions,
  object_key text NOT NULL UNIQUE, object_version text, original_name varchar(255) NOT NULL,
  byte_size bigint NOT NULL CHECK (byte_size>0), sha256 sha256_hex, media_type text NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('RAW','REFERENCE','ARTIFACT')),
  storage_status text NOT NULL CHECK(storage_status IN ('VERIFYING','READY','REJECTED')),
  uploaded_by uuid NOT NULL REFERENCES users, created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(session_id,id,purpose), CHECK (purpose='ARTIFACT' OR session_id IS NOT NULL),
  CHECK (storage_status<>'READY' OR sha256 IS NOT NULL),
  CHECK (purpose<>'RAW' OR byte_size<=1073741824),
  CHECK (purpose<>'REFERENCE' OR byte_size<=10485760)
);
CREATE TABLE uploads (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid NOT NULL REFERENCES sessions,
  uploader_id uuid NOT NULL REFERENCES users, purpose text NOT NULL CHECK(purpose IN ('RAW','REFERENCE')),
  storage_upload_id text NOT NULL UNIQUE, expected_size bigint NOT NULL, expected_sha256 sha256_hex,
  part_size positive_int NOT NULL DEFAULT 16777216, expires_at timestamptz NOT NULL,
  status text NOT NULL CHECK(status IN ('INITIATED','UPLOADING','COMPLETING','COMPLETED','EXPIRED','ABORTED','FAILED')),
  file_object_id uuid UNIQUE, error_code text, idempotency_key varchar(128) NOT NULL,
  original_name varchar(255) NOT NULL, media_type text NOT NULL, schema_version text,
  UNIQUE(uploader_id,session_id,idempotency_key),
  FOREIGN KEY (session_id,file_object_id,purpose) REFERENCES file_objects(session_id,id,purpose),
  CHECK (status<>'COMPLETED' OR file_object_id IS NOT NULL),
  CHECK (expected_size BETWEEN 1 AND CASE WHEN purpose='RAW' THEN 1073741824 ELSE 10485760 END)
);
CREATE TABLE datasets (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid NOT NULL REFERENCES sessions,
  version_no positive_int NOT NULL, raw_file_id uuid NOT NULL UNIQUE, schema_version text NOT NULL,
  purpose text GENERATED ALWAYS AS ('RAW') STORED, verified_sha256 sha256_hex,
  canonical_dataset_id uuid, state text NOT NULL CHECK(state IN ('VERIFYING','AVAILABLE','REJECTED','DUPLICATE')),
  UNIQUE(session_id,version_no), UNIQUE(session_id,id), UNIQUE(session_id,id,verified_sha256),
  FOREIGN KEY (session_id,raw_file_id,purpose) REFERENCES file_objects(session_id,id,purpose),
  FOREIGN KEY (session_id,canonical_dataset_id,verified_sha256) REFERENCES datasets(session_id,id,verified_sha256),
  CHECK ((state='DUPLICATE')=(canonical_dataset_id IS NOT NULL)),
  CHECK (id<>canonical_dataset_id), CHECK (state NOT IN ('AVAILABLE','DUPLICATE') OR verified_sha256 IS NOT NULL)
);
CREATE UNIQUE INDEX canonical_hash ON datasets(session_id,verified_sha256)
  WHERE canonical_dataset_id IS NULL AND verified_sha256 IS NOT NULL;
ALTER TABLE sessions ADD FOREIGN KEY (id,selected_dataset_id) REFERENCES datasets(session_id,id);
CREATE TABLE reference_observations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid NOT NULL REFERENCES sessions,
  file_id uuid, source text NOT NULL CHECK(source IN ('APP_SCREENSHOT','MANUAL_NOTE')),
  purpose text GENERATED ALWAYS AS ('REFERENCE') STORED, reference_date date, metric_code text,
  original_label text, reported_value numeric, reported_unit text, notes text,
  entered_by uuid NOT NULL REFERENCES users, verified_by uuid REFERENCES users,
  CHECK (source<>'APP_SCREENSHOT' OR file_id IS NOT NULL),
  FOREIGN KEY (session_id,file_id,purpose) REFERENCES file_objects(session_id,id,purpose)
);
CREATE TABLE processing_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), kind job_kind NOT NULL, session_id uuid,
  session_type measurement, dataset_id uuid, session_revision_id uuid, profile_id uuid,
  profile_state text GENERATED ALWAYS AS ('PUBLISHED') STORED, depends_on_run_id uuid,
  dependency_kind job_kind GENERATED ALWAYS AS ('QC'::job_kind) STORED,
  fingerprint sha256_hex NOT NULL UNIQUE, status job_state NOT NULL DEFAULT 'QUEUED',
  progress smallint NOT NULL DEFAULT 0 CHECK(progress BETWEEN 0 AND 100), stage text NOT NULL,
  available_after timestamptz NOT NULL DEFAULT now(), lease_owner text, lease_expires_at timestamptz,
  attempt_no integer NOT NULL DEFAULT 0 CHECK(attempt_no>=0), error_code text, result_summary jsonb,
  requested_by uuid NOT NULL REFERENCES users, created_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((status='RUNNING' AND lease_owner IS NOT NULL AND lease_expires_at IS NOT NULL)
    OR (status<>'RUNNING' AND lease_owner IS NULL AND lease_expires_at IS NULL)),
  CHECK (num_nonnulls(session_id,session_type,dataset_id,session_revision_id,profile_id)
    = CASE WHEN kind='EXPORT' THEN 0 ELSE 5 END),
  CHECK ((kind='ANALYSIS')=(depends_on_run_id IS NOT NULL)),
  UNIQUE(id,kind), UNIQUE(session_id,id,kind), UNIQUE(id,kind,dataset_id,session_revision_id,profile_id),
  FOREIGN KEY(session_id,session_type) REFERENCES sessions(id,session_type),
  FOREIGN KEY(session_id,dataset_id) REFERENCES datasets(session_id,id),
  FOREIGN KEY(session_id,session_revision_id) REFERENCES session_revisions(session_id,id),
  FOREIGN KEY(profile_id,session_type,profile_state) REFERENCES analysis_profiles(id,session_type,state),
  FOREIGN KEY(depends_on_run_id,dependency_kind,dataset_id,session_revision_id,profile_id)
    REFERENCES processing_runs(id,kind,dataset_id,session_revision_id,profile_id)
);
CREATE INDEX queue_ready ON processing_runs(status,available_after) WHERE status='QUEUED';
CREATE INDEX lease_timeout ON processing_runs(lease_expires_at) WHERE status='RUNNING';
CREATE TABLE job_attempts (
  run_id uuid REFERENCES processing_runs, attempt_no positive_int, worker_id text NOT NULL,
  started_at timestamptz NOT NULL, heartbeat_at timestamptz NOT NULL, ended_at timestamptz,
  outcome text, error_summary text, PRIMARY KEY(run_id,attempt_no)
);
CREATE TABLE qc_reports (
  run_id uuid PRIMARY KEY, kind job_kind GENERATED ALWAYS AS ('QC'::job_kind) STORED,
  verdict text NOT NULL CHECK(verdict IN ('PASS','WARN','BLOCKED')), counts_json jsonb NOT NULL,
  findings_json jsonb NOT NULL, capabilities_json jsonb NOT NULL, clock_assumptions_json jsonb NOT NULL,
  FOREIGN KEY(run_id,kind) REFERENCES processing_runs(id,kind)
);
CREATE TABLE metric_results (
  run_id uuid, kind job_kind GENERATED ALWAYS AS ('ANALYSIS'::job_kind) STORED, metric_code text,
  value_numeric numeric, value_json jsonb, unit text, reason_code text, method_version text NOT NULL,
  status text NOT NULL CHECK(status IN ('AVAILABLE','NOT_COMPUTABLE','NOT_APPLICABLE')),
  n_used bigint CHECK(n_used>=0), n_excluded bigint CHECK(n_excluded>=0),
  PRIMARY KEY (run_id,metric_code), FOREIGN KEY(run_id,kind) REFERENCES processing_runs(id,kind),
  CHECK (value_json IS NULL OR value_json<>'null'::jsonb),
  CHECK (value_numeric IS NULL OR (value_numeric > '-Infinity'::numeric AND value_numeric < 'Infinity'::numeric)),
  CHECK ((status='AVAILABLE' AND num_nonnulls(value_numeric,value_json)=1 AND reason_code IS NULL)
    OR (status<>'AVAILABLE' AND num_nonnulls(value_numeric,value_json)=0 AND reason_code IS NOT NULL))
);
CREATE TABLE result_artifacts (
  run_id uuid REFERENCES processing_runs, file_id uuid REFERENCES file_objects,
  kind text NOT NULL CHECK(kind IN ('SIGNAL_ENVELOPE','LABEL_TIMELINE','DETAIL_REPORT','EXPORT')),
  metadata_json jsonb NOT NULL, PRIMARY KEY(run_id,file_id)
);
CREATE TABLE reviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), run_id uuid NOT NULL, reviewer_id uuid NOT NULL REFERENCES users,
  kind job_kind GENERATED ALWAYS AS ('ANALYSIS'::job_kind) STORED, decision text NOT NULL CHECK(decision IN ('ACCEPTED','REJECTED')),
  reason explanation NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY(run_id,kind) REFERENCES processing_runs(id,kind)
);
CREATE INDEX review_recent ON reviews(run_id,created_at DESC);
CREATE TABLE result_selections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), session_id uuid NOT NULL REFERENCES sessions, run_id uuid NOT NULL,
  kind job_kind GENERATED ALWAYS AS ('ANALYSIS'::job_kind) STORED, selected_by uuid NOT NULL REFERENCES users,
  reason explanation NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY(session_id,run_id,kind) REFERENCES processing_runs(session_id,id,kind)
);
CREATE INDEX selection_recent ON result_selections(session_id,created_at DESC);
CREATE TABLE export_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), job_run_id uuid NOT NULL UNIQUE,
  kind job_kind GENERATED ALWAYS AS ('EXPORT'::job_kind) STORED, requested_by uuid NOT NULL REFERENCES users,
  format text NOT NULL CHECK(format IN ('CSV','XLSX','PDF')), preview boolean NOT NULL, historical boolean NOT NULL,
  input_snapshot jsonb NOT NULL, file_id uuid REFERENCES file_objects, CHECK(NOT(preview AND historical)),
  FOREIGN KEY(job_run_id,kind) REFERENCES processing_runs(id,kind)
);
CREATE TABLE export_run_inputs (
  export_request_id uuid REFERENCES export_requests, analysis_run_id uuid,
  kind job_kind GENERATED ALWAYS AS ('ANALYSIS'::job_kind) STORED,
  PRIMARY KEY(export_request_id,analysis_run_id),
  FOREIGN KEY(analysis_run_id,kind) REFERENCES processing_runs(id,kind)
);
CREATE TABLE audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), actor_id uuid REFERENCES users, action text NOT NULL,
  target_type text NOT NULL, target_id uuid NOT NULL, request_id uuid NOT NULL,
  occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(), metadata jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX audit_target ON audit_logs(target_type,target_id,occurred_at DESC);
CREATE INDEX audit_actor ON audit_logs(actor_id,occurred_at DESC);

CREATE FUNCTION freeze_record() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_TABLE_NAME='analysis_profiles' THEN
    IF OLD.state='DRAFT' THEN
      IF TG_OP='DELETE' THEN RETURN OLD; END IF;
      RETURN NEW;
    END IF;
  END IF;
  RAISE EXCEPTION 'Immutable record in %',TG_TABLE_NAME USING ERRCODE='23514';
END $$;
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['analysis_profiles','session_revisions','qc_reports','metric_results',
      'reviews','result_selections','audit_logs','export_run_inputs'] LOOP
    EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON %I
                    FOR EACH ROW EXECUTE FUNCTION freeze_record()',t);
  END LOOP;
END $$;
CREATE INDEX ON study_analysis_policies(default_profile_id);
CREATE INDEX ON study_participants(participant_id);
CREATE INDEX ON staff_assignments(study_participant_id);
CREATE INDEX ON staff_assignments(staff_user_id);
CREATE INDEX ON auth_sessions(user_id);
CREATE INDEX ON sessions(study_participant_id);
CREATE INDEX ON sessions(selected_dataset_id);
CREATE INDEX ON sessions(current_revision_id);
CREATE INDEX ON session_revisions(created_by);
CREATE INDEX ON file_objects(uploaded_by);
CREATE INDEX ON uploads(session_id);
CREATE INDEX ON uploads(uploader_id);
CREATE INDEX ON datasets(canonical_dataset_id);
CREATE INDEX ON reference_observations(session_id);
CREATE INDEX ON reference_observations(file_id);
CREATE INDEX ON reference_observations(entered_by);
CREATE INDEX ON reference_observations(verified_by);
CREATE INDEX ON processing_runs(dataset_id);
CREATE INDEX ON processing_runs(session_revision_id);
CREATE INDEX ON processing_runs(profile_id);
CREATE INDEX ON processing_runs(depends_on_run_id);
CREATE INDEX ON processing_runs(requested_by);
CREATE INDEX ON result_artifacts(file_id);
CREATE INDEX ON reviews(reviewer_id);
CREATE INDEX ON result_selections(run_id);
CREATE INDEX ON result_selections(selected_by);
CREATE INDEX ON export_requests(requested_by);
CREATE INDEX ON export_requests(file_id);
CREATE INDEX ON export_run_inputs(analysis_run_id);
COMMIT;
