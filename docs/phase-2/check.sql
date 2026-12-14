-- Run only on an empty test schema after schema.sql. No persistent fixtures.
BEGIN;
DO $$
DECLARE
  u uuid; p uuid; study uuid; e uuid; s uuid; s2 uuid;
  rev uuid:=gen_random_uuid(); rev2 uuid:=gen_random_uuid(); raw uuid; raw2 uuid;
  d uuid; prof uuid; q uuid; a uuid;
BEGIN
  INSERT INTO users(username,password_hash,role) VALUES('NV1','fixture','STAFF') RETURNING id INTO u;
  INSERT INTO participants(participant_code) VALUES('P03') RETURNING id INTO p;
  INSERT INTO studies(code,name,default_timezone) VALUES('ST','Test','Asia/Ho_Chi_Minh') RETURNING id INTO study;
  INSERT INTO study_participants(study_id,participant_id) VALUES(study,p) RETURNING id INTO e;
  INSERT INTO staff_assignments(study_participant_id,staff_user_id,can_upload) VALUES(e,u,true);
  BEGIN
    INSERT INTO staff_assignments(study_participant_id,staff_user_id) VALUES(e,u);
    RAISE EXCEPTION 'duplicate grant';
  EXCEPTION WHEN unique_violation THEN NULL; END;
  INSERT INTO sessions(study_participant_id,session_code,session_type,current_revision_id)
    VALUES(e,'F1','FOCUS',rev) RETURNING id INTO s;
  INSERT INTO sessions(study_participant_id,session_code,session_type,current_revision_id)
    VALUES(e,'F2','FOCUS',rev2) RETURNING id INTO s2;
  INSERT INTO session_revisions(id,session_id,revision_no,experiment_date,timezone,metadata_json,change_reason,created_by)
    VALUES(rev,s,1,'2026-12-14','UTC','{}','test',u),(rev2,s2,1,'2026-12-14','UTC','{}','test',u);
  SET CONSTRAINTS ALL IMMEDIATE;
  BEGIN
    UPDATE sessions SET current_revision_id=rev2 WHERE id=s;
    RAISE EXCEPTION 'foreign revision';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  INSERT INTO file_objects(session_id,object_key,original_name,byte_size,sha256,media_type,purpose,storage_status,uploaded_by)
    VALUES(s,'raw/1','1.csv',80,repeat('a',64),'text/csv','RAW','READY',u) RETURNING id INTO raw;
  INSERT INTO file_objects(session_id,object_key,original_name,byte_size,sha256,media_type,purpose,storage_status,uploaded_by)
    VALUES(s,'raw/2','2.csv',80,repeat('a',64),'text/csv','RAW','READY',u) RETURNING id INTO raw2;
  INSERT INTO datasets(session_id,version_no,raw_file_id,schema_version,verified_sha256,state)
    VALUES(s,1,raw,'v1',repeat('a',64),'AVAILABLE') RETURNING id INTO d;
  BEGIN
    INSERT INTO datasets(session_id,version_no,raw_file_id,schema_version,verified_sha256,state)
      VALUES(s,2,raw2,'v1',repeat('a',64),'AVAILABLE');
    RAISE EXCEPTION 'duplicate hash';
  EXCEPTION WHEN unique_violation THEN NULL; END;
  INSERT INTO datasets(session_id,version_no,raw_file_id,schema_version,verified_sha256,state,canonical_dataset_id)
    VALUES(s,2,raw2,'v1',repeat('a',64),'DUPLICATE',d);
  BEGIN
    UPDATE sessions SET selected_dataset_id=d WHERE id=s2;
    RAISE EXCEPTION 'foreign dataset';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  INSERT INTO analysis_profiles(code,version_no,session_type,schema_json,qc_policy_json,pipeline_name,pipeline_version,config_json,code_digest)
    VALUES('basic',1,'FOCUS','{}','{}','stats','1','{}',repeat('b',64)) RETURNING id INTO prof;
  BEGIN
    INSERT INTO study_analysis_policies(study_id,session_type,default_profile_id) VALUES(study,'FOCUS',prof);
    RAISE EXCEPTION 'draft used';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  UPDATE analysis_profiles SET state='PUBLISHED' WHERE id=prof;
  BEGIN
    UPDATE analysis_profiles SET pipeline_version='2' WHERE id=prof;
    RAISE EXCEPTION 'published profile modified';
  EXCEPTION WHEN check_violation THEN NULL; END;
  INSERT INTO study_analysis_policies(study_id,session_type,default_profile_id) VALUES(study,'FOCUS',prof);
  INSERT INTO processing_runs(kind,session_id,session_type,dataset_id,session_revision_id,profile_id,fingerprint,stage,requested_by,status)
    VALUES('QC',s,'FOCUS',d,rev,prof,repeat('c',64),'done',u,'SUCCEEDED') RETURNING id INTO q;
  INSERT INTO qc_reports(run_id,verdict,counts_json,findings_json,capabilities_json,clock_assumptions_json)
    VALUES(q,'PASS','{}','[]','{}','{}');
  INSERT INTO processing_runs(kind,session_id,session_type,dataset_id,session_revision_id,profile_id,fingerprint,stage,requested_by,depends_on_run_id,status)
    VALUES('ANALYSIS',s,'FOCUS',d,rev,prof,repeat('d',64),'done',u,q,'SUCCEEDED') RETURNING id INTO a;
  BEGIN
    INSERT INTO metric_results(run_id,metric_code,value_numeric,method_version,status,reason_code)
      VALUES(a,'score',0,'v1','NOT_COMPUTABLE','UNDEFINED');
    RAISE EXCEPTION 'fake zero';
  EXCEPTION WHEN check_violation THEN NULL; END;
  INSERT INTO metric_results(run_id,metric_code,method_version,status,reason_code)
    VALUES(a,'score','v1','NOT_COMPUTABLE','UNDEFINED');
  BEGIN
    INSERT INTO result_selections(session_id,run_id,selected_by,reason) VALUES(s2,a,u,'test');
    RAISE EXCEPTION 'foreign result';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  RAISE NOTICE 'PASS: submission, duplicate canonicalization, QC and analysis, eight rejected invalid writes';
END $$;
ROLLBACK;
