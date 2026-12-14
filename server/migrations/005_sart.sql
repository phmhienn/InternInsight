ALTER TABLE uploads DROP CONSTRAINT uploads_purpose_check,
  ADD CHECK(purpose IN ('RAW','REFERENCE','SART'));
ALTER TABLE file_objects DROP CONSTRAINT file_objects_purpose_check,
  ADD CHECK(purpose IN ('RAW','REFERENCE','SART','ARTIFACT')),
  ADD CHECK(purpose<>'SART' OR byte_size<=10485760);
CREATE TABLE sart_reports (
  file_id uuid PRIMARY KEY REFERENCES file_objects,
  summary jsonb NOT NULL
);
CREATE TRIGGER freeze_sart BEFORE UPDATE OR DELETE ON sart_reports
    FOR EACH ROW EXECUTE FUNCTION freeze_record();
