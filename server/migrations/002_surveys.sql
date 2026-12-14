CREATE TABLE trial_nights (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES study_participants,
  experiment_date date NOT NULL, night_no positive_int,
  UNIQUE(enrollment_id,experiment_date), UNIQUE(enrollment_id,night_no),
  UNIQUE(enrollment_id,id)
);
ALTER TABLE sessions ADD COLUMN night_id uuid;
ALTER TABLE sessions ADD FOREIGN KEY (study_participant_id,night_id)
  REFERENCES trial_nights(enrollment_id,id);
CREATE INDEX ON sessions(night_id);
ALTER TABLE session_revisions ADD COLUMN night_id uuid REFERENCES trial_nights;
CREATE TABLE survey_templates (
  kind text, version positive_int, questions jsonb NOT NULL,
  PRIMARY KEY(kind,version)
);
CREATE TABLE survey_responses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES study_participants,
  night_id uuid, session_id uuid REFERENCES sessions,
  kind text NOT NULL CHECK(kind IN ('BASELINE','PRE','FOCUS','SLEEP')),
  template_version positive_int NOT NULL,
  submitted_by uuid NOT NULL REFERENCES users,
  recorded_at timestamptz NOT NULL, received_at timestamptz NOT NULL DEFAULT now(),
  answers jsonb NOT NULL CHECK(jsonb_typeof(answers)='object' AND answers <> '{}'),
  replaces_id uuid UNIQUE REFERENCES survey_responses,
  revision_no positive_int NOT NULL,
  FOREIGN KEY(kind,template_version) REFERENCES survey_templates,
  FOREIGN KEY(enrollment_id,night_id) REFERENCES trial_nights(enrollment_id,id),
  CHECK((kind='BASELINE')=(night_id IS NULL)),
  CHECK((kind IN ('FOCUS','SLEEP'))=(session_id IS NOT NULL))
);
CREATE UNIQUE INDEX baseline_first ON survey_responses(enrollment_id)
  WHERE kind='BASELINE' AND replaces_id IS NULL;
CREATE UNIQUE INDEX post_first ON survey_responses(session_id)
  WHERE session_id IS NOT NULL AND replaces_id IS NULL;
CREATE INDEX ON survey_responses(enrollment_id,recorded_at);
CREATE TABLE survey_session_links (
  post_id uuid PRIMARY KEY REFERENCES survey_responses,
  prior_id uuid REFERENCES survey_responses,
  session_revision_id uuid NOT NULL REFERENCES session_revisions,
  method text NOT NULL CHECK(method IN ('EXPLICIT','UNPAIRED'))
);
CREATE INDEX ON survey_session_links(prior_id);
CREATE TRIGGER survey_frozen BEFORE UPDATE OR DELETE ON survey_responses FOR EACH ROW EXECUTE FUNCTION freeze_record();
CREATE TRIGGER template_frozen BEFORE UPDATE OR DELETE ON survey_templates FOR EACH ROW EXECUTE FUNCTION freeze_record();
CREATE TRIGGER link_frozen BEFORE UPDATE OR DELETE ON survey_session_links FOR EACH ROW EXECUTE FUNCTION freeze_record();
ALTER TABLE idempotency_records ADD COLUMN resource_version integer;
CREATE TABLE login_attempts (
  key sha256_hex PRIMARY KEY, attempts int NOT NULL, since timestamptz NOT NULL DEFAULT now()
);
