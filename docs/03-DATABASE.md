# Cơ sở dữ liệu cho thử nghiệm theo ngày

PostgreSQL lưu metadata, quyền, job và chỉ số; object storage lưu CSV gốc, ảnh và artifact phân tích. Không chèn hơn sáu triệu mẫu của một đêm thành từng hàng PostgreSQL trong bản đầu.

## 1. ERD chính

```mermaid
erDiagram
  USERS |o--o| PARTICIPANTS : optional_self_account
  STUDIES ||--o{ STUDY_PARTICIPANTS : includes
  STUDIES ||--o{ STUDY_ANALYSIS_POLICIES : configures
  ANALYSIS_PROFILES ||--o{ STUDY_ANALYSIS_POLICIES : selects
  PARTICIPANTS ||--o{ STUDY_PARTICIPANTS : joins
  STUDY_PARTICIPANTS ||--o{ STAFF_ASSIGNMENTS : authorizes
  USERS ||--o{ STAFF_ASSIGNMENTS : assigned
  STUDY_PARTICIPANTS ||--o{ EXPECTED_SESSIONS : schedules
  STUDY_PARTICIPANTS ||--o{ SESSIONS : records
  SESSIONS ||--|{ SESSION_REVISIONS : describes
  SESSIONS ||--o{ DATASETS : versions
  SESSIONS ||--o{ REFERENCE_OBSERVATIONS : references
  FILE_OBJECTS ||--o| DATASETS : raw_source
  SESSIONS ||--o{ UPLOADS : receives
  FILE_OBJECTS |o--o| UPLOADS : completes
  FILE_OBJECTS |o--o{ REFERENCE_OBSERVATIONS : screenshot
  DATASETS |o--o{ PROCESSING_RUNS : processes
  SESSION_REVISIONS |o--o{ PROCESSING_RUNS : snapshots
  ANALYSIS_PROFILES |o--o{ PROCESSING_RUNS : configures
  PROCESSING_RUNS ||--o{ JOB_ATTEMPTS : executes
  PROCESSING_RUNS ||--o| QC_REPORTS : checks
  PROCESSING_RUNS ||--o{ METRIC_RESULTS : computes
  PROCESSING_RUNS ||--o{ RESULT_ARTIFACTS : generates
  FILE_OBJECTS ||--o| RESULT_ARTIFACTS : stores
  PROCESSING_RUNS ||--o{ REVIEWS : reviews
  USERS ||--o{ REVIEWS : decides
  SESSIONS ||--o{ RESULT_SELECTIONS : selects
  PROCESSING_RUNS ||--o{ RESULT_SELECTIONS : selected
  PROCESSING_RUNS ||--o| EXPORT_REQUESTS : executes
  EXPORT_REQUESTS ||--|{ EXPORT_RUN_INPUTS : includes
  PROCESSING_RUNS ||--o{ EXPORT_RUN_INPUTS : input_result
```

Các bảng quy ước có UUID PK, created_at/created_by; bảng có thể sửa thêm updated_at/version. Snapshot và kết quả là append-only. Thời điểm timestamptz/UTC, `experiment_date` là DATE, múi giờ IANA lưu rõ trong revision. Không xóa cascade lịch sử đã xử lý.

## 2. Tài khoản và phạm vi

| Bảng | Trường chính và ràng buộc |
| --- | --- |
| users | username/email unique chuẩn hóa, password_hash, role ADMIN/STAFF/PARTICIPANT, active, must_change_password |
| participants | participant_code unique, linked_user_id nullable unique, active; không bắt buộc tài khoản |
| studies | code unique, name, description, status DRAFT/RUNNING/CLOSED, default_timezone |
| study_analysis_policies | study_id, session_type, default_profile_id, auto_analyze; unique(study_id, session_type), profile phải đúng loại và PUBLISHED |
| study_participants | study_id, participant_id, active, schedule_version; unique(study_id, participant_id) |
| staff_assignments | study_participant_id, staff_user_id, can_upload, can_review, can_export, granted_at, revoked_at nullable; một phân công hiện hành mỗi cặp |
| expected_sessions | study_participant_id, experiment_date, session_type, expected_count; unique theo người/ngày/loại; expected_count > 0 |
| auth_sessions | user_id, hashed_token, expires_at, revoked_at nullable; không lưu token thô |
| idempotency_records | user_id, route, key, request_hash, state, resource_type/id nullable, expires_at; unique(user_id, route, key) |

Participant tài khoản chỉ truy cập `linked_user_id` của mình. Staff cần assignment chưa bị thu hồi và quyền hành động tương ứng. Admin có quyền vận hành nhưng truy cập/xuất vẫn có audit. Không lưu dữ liệu nhận dạng riêng nếu không phục vụ quy trình; nếu cần, tách vùng truy cập hạn chế khỏi mã dùng trong export phân tích.

idempotency_records kiểm tra cùng key khác payload và truy xuất lại tài nguyên đã tạo khi client mất phản hồi. Không cache kết quả để bỏ qua kiểm tra quyền hiện hành. Record IN_PROGRESS được reconcile theo tài nguyên/transaction trước khi cho retry; TTL mặc định đề xuất 24 giờ.

## 3. Phiên và tệp

| Bảng | Trường chính và ràng buộc |
| --- | --- |
| sessions | study_participant_id, session_code, session_type FOCUS/SLEEP, current_revision_id, selected_dataset_id nullable, archived_at nullable, quarantined_at nullable, quarantine_reason nullable, version; unique(session_code) |
| session_revisions | session_id, revision_no, experiment_date, timezone, started_at nullable, ended_at nullable, device_model nullable, firmware nullable, sampling_rate_hz nullable, metadata_json, change_reason; unique(session_id, revision_no) |
| file_objects | session_id nullable cho export nhiều phiên, object_key unique, object_version nullable, original_name, byte_size, sha256 nullable đến khi verify, media_type, purpose RAW/REFERENCE/ARTIFACT, storage_status VERIFYING/READY/REJECTED, uploaded_by |
| uploads | session_id, uploader_id, purpose, storage_upload_id, expected_size, expected_sha256 nullable, part_size, expires_at, status, file_object_id nullable unique, error_code nullable, idempotency_key |
| datasets | session_id, version_no, raw_file_id unique, schema_version, verified_sha256 nullable, canonical_dataset_id nullable, state VERIFYING/AVAILABLE/REJECTED/DUPLICATE; unique(session_id, version_no); partial unique(session_id, verified_sha256) cho bản canonical có hash |
| reference_observations | session_id, file_id nullable, source APP_SCREENSHOT/MANUAL_NOTE, reference_date nullable, metric_code nullable, original_label nullable, reported_value nullable, reported_unit nullable, notes, entered_by, verified_by nullable |

`metadata_json` có cấu trúc theo schema cho audio condition, tracks, planned/actual playback, units, timestamp semantics và ghi chú. Version sau đóng băng cấu trúc; không thực thi biểu thức từ JSON. metadata revision đổi bất kỳ đầu vào phân tích nào làm kết quả cũ stale so với phiên hiện hành.

FK dạng current_revision_id/selected_dataset_id cần kiểm tra cùng session, không chỉ tồn tại. Khi upload complete tạo dataset VERIFYING, enqueue QC; worker tính hash, xác minh toàn vẹn trước khi đổi AVAILABLE. Kết quả kiểm tra cấu trúc lỗi không xóa raw file; dataset vẫn có thể AVAILABLE nếu toàn vẹn tệp nhưng QC BLOCKED. REJECTED dành cho lỗi toàn vẹn/định dạng tệp không được phép, giữ theo chính sách cách ly.

S3 multipart part list là nguồn sự thật khi resume/complete; không chỉ tin ETag do client gửi. Có thể cache part metadata nhưng không coi cache là bằng chứng hoàn tất. Original filename không tham gia đường dẫn object.

Tạo dataset version và kiểm tra hash trùng phải khóa session. Hash được tính sau complete nên upload khác có thể đã tạo dataset VERIFYING trước khi phát hiện trùng. Worker đánh dấu bản mới DUPLICATE, đặt canonical_dataset_id về bản AVAILABLE cùng session và không tạo bản canonical thứ hai. Partial unique chỉ áp dụng bản canonical (`canonical_dataset_id IS NULL AND verified_sha256 IS NOT NULL`). API trả liên kết bản canonical khi đọc trạng thái; select-dataset/check/analyze resolve alias và vẫn kiểm tra lại revision/profile. Bản sao thô chỉ được dọn nếu không thuộc lịch sử cần giữ theo policy đã xác nhận. Không dedup/cấp liên kết xuyên participant.

canonical_dataset_id không được trỏ sang session khác, chính nó hoặc một bản DUPLICATE; không tạo chuỗi alias/vòng lặp. Nếu QC phát hiện trùng, input phân tích tiếp theo chuyển sang canonical và lấy/tạo QC của đúng canonical/revision/profile; không đưa QC của alias vào ANALYSIS yêu cầu dataset khác. selected_dataset_id nếu trỏ bản alias phải được chuẩn hóa về canonical trong cùng transaction có tăng version.

Ảnh REFERENCE được complete với kiểm tra magic bytes, giải mã ảnh trong giới hạn pixel/dung lượng, hash và kích thước trước READY; không dùng QC profile cho CSV để xử lý ảnh. File RAW chỉ READY sau verify; QC schema BLOCKED không tự xóa tệp toàn vẹn. file_objects.session_id bắt buộc với RAW/REFERENCE và artifact của một phiên. File export nhiều phiên có session_id=null, bắt buộc liên kết export_request và tập export_run_inputs để kiểm tra toàn bộ scope.

## 4. Phân tích và kết quả

| Bảng | Trường chính và ràng buộc |
| --- | --- |
| analysis_profiles | code, version_no, state DRAFT/PUBLISHED, session_type, schema_json, label_mapping_json nullable, qc_policy_json, pipeline_name/version, config_json, code_digest; unique(code, version_no); PUBLISHED bất biến |
| processing_runs | dataset_id?, session_revision_id?, profile_id?, kind QC/ANALYSIS/EXPORT, depends_on_run_id nullable, fingerprint, status, progress, stage, available_after, lease_owner nullable, lease_expires_at nullable, attempt_no, error_code nullable, result_summary nullable; unique fingerprint; ba FK input bắt buộc cho QC/ANALYSIS, null cho EXPORT |
| job_attempts | run_id, attempt_no, worker_id, started_at, heartbeat_at, ended_at nullable, outcome, error_summary nullable; unique(run_id, attempt_no) |
| qc_reports | run_id unique, verdict, counts_json, findings_json, capabilities_json, clock_assumptions_json |
| metric_results | run_id, metric_code, value_numeric nullable, value_json nullable, unit nullable, status, reason_code nullable, n_used nullable, n_excluded nullable, method_version; unique(run_id, metric_code) |
| result_artifacts | run_id, file_id, kind SIGNAL_ENVELOPE/LABEL_TIMELINE/DETAIL_REPORT/EXPORT, metadata_json |
| reviews | run_id, reviewer_id, decision ACCEPTED/REJECTED, reason, created_at; append-only |
| result_selections | session_id, run_id, selected_by, reason, created_at; append-only, bản mới nhất là lựa chọn hiện hành |
| export_requests | job_run_id unique, requested_by, format CSV/XLSX/PDF, preview, input_snapshot, file_id nullable; input_snapshot lưu review/selection và giới hạn quyền lúc yêu cầu |
| export_run_inputs | export_request_id, analysis_run_id; unique cặp, mỗi analysis run phải SUCCEEDED |
| audit_logs | actor_id, action, target_type/id, request_id, occurred_at, metadata tối thiểu; append-only |

Fingerprint QC/ANALYSIS chứa dataset ID, file object/version bất biến, metadata revision ID, profile version, kind và dependency fingerprint; tạo lại cùng input trả cùng run, không enqueue trùng. QC được enqueue trước khi có hash nên dùng object identity, sau verify bổ sung SHA-256 vào provenance; không thay fingerprint giữa chừng. Retry lỗi hạ tầng tạo attempt mới của cùng run, không ghi đè artifact đã commit. Muốn thay phương pháp/config phải publish profile mới và tạo run khác.

ANALYSIS phụ thuộc đúng QC của cùng dataset/revision/profile. PROFILE chưa đủ mapping vẫn cho nhóm mô tả; cờ capability quyết định nhóm nhãn/score. EXPORT nhận input từ export_run_inputs, không dùng một dataset_id để đại diện nhiều phiên; fingerprint gồm requester, format, danh sách analysis run và snapshot review/selection. Không export “latest” khác kết quả đang xem.

Review/selection chỉ nhận run ANALYSIS SUCCEEDED. Selection dùng cho báo cáo chính thức phải có review mới nhất ACCEPTED, cùng selected_dataset và current_revision; session không archived/quarantined. Nếu stale thì chỉ đọc như lịch sử, không đưa vào xu hướng hiện hành. Trước review UI có thể xem preview run mới nhất đúng input, nhưng nhãn “Chưa xác nhận” phải rõ. Xuất lịch sử cho phép chọn runId rõ ràng và giữ nhãn lịch sử, không sửa bản cũ. Review/selection mới khóa session và kiểm tra version để tránh hai người chọn đè; selection cập nhật tăng version phiên trong cùng transaction.

Nếu một metric có status AVAILABLE thì có giá trị và đơn vị khi phù hợp; NOT_COMPUTABLE/NOT_APPLICABLE có value=null và reason. Không cho cả value_numeric và value_json cùng có giá trị. Bảng metric chỉ lưu giá trị tổng hợp, series lớn nằm trong artifact.

## 5. Đồng thời và index

- Mọi FK dùng join có index. Sessions qua enrollment; revisions index `(session_id, revision_no DESC)` và `(experiment_date)`; expected_sessions index `(study_participant_id, experiment_date)`.
- Queue index `(status, available_after)` và `(lease_expires_at)` cho RUNNING; worker claim trong transaction ngắn, không giữ khóa DB suốt tác vụ.
- Publish kết quả bằng compare-and-swap run_id + lease_owner + attempt_no. Attempt hết lease không được ghi đè attempt mới.
- Upload complete idempotent theo user/session/key; DB và object store không có transaction chung nên cần reconciliation cho COMPLETING, object mồ côi và multipart hết hạn.
- Metadata PATCH yêu cầu version; giữ revision cũ. Các run đã enqueue gắn revision cụ thể, không đọc cấu hình phiên hiện hành giữa chừng.
- Audit, private file access và quyền participant/staff áp dụng cả join từ run/artifact/file trở về session. Không cấp quyền chỉ vì user từng upload file.
- Quarantine khóa session, thu hồi lease/hủy run QUEUED/RUNNING có input thuộc phiên và mọi export đang chờ/chạy có chứa phiên; admin vẫn đọc lịch sử để xử lý. Run SUCCEEDED cũ không bị sửa nội dung nhưng không được chia sẻ/tải theo quyền participant/staff. Worker kiểm tra quarantine trước commit để không công bố kết quả sau lệnh cách ly.

[Bản vật lý PostgreSQL](phase-2/schema.sql) và [ca kiểm tra](phase-2/check.sql) dùng để thử trên schema trống. Khi tạo migration ở Phase 3, giữ các khóa cùng phiên và áp dụng [giao dịch dịch vụ](10-PHASE-2.md) cho quyền, trạng thái, JSON và ghi đồng thời. UUID không thay thế phân quyền.
