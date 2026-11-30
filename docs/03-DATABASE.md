# Thiết kế cơ sở dữ liệu InternInsight

PostgreSQL lưu dữ liệu quan hệ, MinIO lưu tệp riêng tư. ERD dưới thể hiện các quan hệ chính; danh sách bảng bổ sung các khóa và ràng buộc cần triển khai. Đây là mô hình logic, chưa phải migration SQL chạy được.

## 1. Quy ước

- Khóa chính UUID, không coi ID khó đoán là cơ chế phân quyền.
- Bảng nghiệp vụ có `created_at`, `updated_at`, `created_by` và `version` để optimistic locking; bảng lịch sử chỉ thêm mới không cần `updated_at/version`.
- Thời điểm dùng `timestamptz`, ngày dùng `date`; giờ `numeric(5,2)`, điểm `numeric(8,4)` khi tính/lưu điểm nguồn và `numeric(4,2)` cho điểm cuối, trọng số `numeric(5,2)`.
- Trạng thái dùng chuỗi có CHECK; các trường được nêu là bắt buộc trừ trường đánh dấu `?`.
- FK dữ liệu đã được sử dụng dùng RESTRICT, không cascade xóa lịch sử; tài khoản và danh mục ngừng dùng bằng `active=false`.
- JSONB chỉ dùng cho snapshot chính sách/kết quả và audit metadata; nhật ký, điểm từng tiêu chí, quan hệ phân công vẫn có cấu trúc.

## 2. ERD chính

```mermaid
erDiagram
  DEPARTMENTS ||--o{ MAJORS : contains
  MAJORS ||--o{ CLASSES : contains
  USERS ||--o| STUDENTS : profile
  USERS ||--o| LECTURERS : profile
  USERS ||--o| COMPANY_SUPERVISORS : profile
  CLASSES ||--o{ STUDENTS : has
  DEPARTMENTS ||--o{ LECTURERS : has
  COMPANIES ||--o{ COMPANY_SUPERVISORS : employs
  INTERNSHIP_PERIODS ||--o{ PERIOD_PARTICIPANTS : enrolls
  STUDENTS ||--o{ PERIOD_PARTICIPANTS : participates
  PERIOD_PARTICIPANTS ||--o| INTERNSHIPS : registers
  COMPANIES ||--o{ INTERNSHIPS : receives
  LECTURERS |o--o{ INTERNSHIPS : supervises
  COMPANY_SUPERVISORS ||--o{ INTERNSHIPS : mentors
  INTERNSHIPS ||--o{ ASSIGNMENT_HISTORY : records
  INTERNSHIPS ||--o| INTERNSHIP_PLANS : plans
  INTERNSHIPS ||--o{ INTERNSHIP_TASKS : tasks
  INTERNSHIPS ||--o{ INTERNSHIP_LOGS : logs
  INTERNSHIPS ||--o| INTERNSHIP_REPORTS : report
  INTERNSHIPS ||--o{ ATTACHMENTS : owns
  EVALUATION_TEMPLATES ||--|{ EVALUATION_CRITERIA : defines
  INTERNSHIP_PERIODS ||--|{ PERIOD_EVALUATION_POLICIES : configures
  EVALUATION_TEMPLATES ||--o{ PERIOD_EVALUATION_POLICIES : selects
  INTERNSHIPS ||--o{ EVALUATIONS : receives
  PERIOD_EVALUATION_POLICIES ||--o{ EVALUATIONS : governs
  USERS ||--o{ EVALUATIONS : authors
  EVALUATIONS ||--o{ EVALUATION_REVISIONS : versions
  EVALUATION_REVISIONS ||--|{ EVALUATION_DETAILS : scores
  EVALUATION_CRITERIA ||--o{ EVALUATION_DETAILS : measures
  INTERNSHIPS ||--o{ INTERNSHIP_RESULTS : publishes
  INTERNSHIPS ||--o{ REVIEW_DECISIONS : reviews
  REVIEW_DECISIONS ||--o| INTERNSHIP_RESULTS : authorizes
  INTERNSHIP_RESULTS ||--o{ RESULT_EVALUATIONS : uses
  EVALUATION_REVISIONS ||--o{ RESULT_EVALUATIONS : contributes
  INTERNSHIP_RESULTS ||--o{ RESULT_CORRECTIONS : corrects
  INTERNSHIPS ||--o| STUDENT_FEEDBACK : feedback
  USERS ||--o{ NOTIFICATIONS : receives
  USERS ||--o{ AUDIT_LOGS : acts
  USERS ||--o{ REFRESH_SESSIONS : authenticates
```

## 3. Danh mục và người dùng

| Bảng | Trường nghiệp vụ | Ràng buộc |
| --- | --- | --- |
| `users` | username, email, password_hash, full_name, phone?, role, active, must_change_password, token_version | Unique username/email sau chuẩn hóa; role ADMIN/STUDENT/LECTURER/COMPANY |
| `departments` | code, name, active | Unique code |
| `majors` | department_id, code, name, active | FK department; unique code |
| `classes` | major_id, code, admission_year, active | FK major; unique code |
| `students` | user_id, student_code, class_id | Unique user_id, student_code; ngành suy ra từ lớp |
| `lecturers` | user_id, lecturer_code, department_id | Unique user_id, lecturer_code |
| `companies` | name, tax_code?, address, website?, active | Unique tax_code khi có, không dùng tên làm khóa |
| `company_supervisors` | user_id, company_id, position | Unique user_id; một công ty/người ở bản đầu |
| `refresh_sessions` | user_id, token_hash, expires_at, revoked_at?, last_used_at? | Không lưu refresh token nguyên văn |

Service kiểm tra profile khớp role trong cùng giao dịch tạo user. Không cho đổi role khi có lịch sử nghiệp vụ; có thể khóa tài khoản và cấp tài khoản riêng nếu cần nhiều vai trò.

## 4. Đợt và hồ sơ

| Bảng | Trường nghiệp vụ | Ràng buộc |
| --- | --- | --- |
| `internship_periods` | code, name, academic_year, semester, registration_start, registration_end, start_date, end_date, status, required_hours, max_daily_hours, min_passing_score, completion_policy, alert_policy | Unique code; start ≤ end; required_hours > 0; chính sách bất biến từ OPEN |
| `period_working_days` | period_id, weekday | Unique(period_id, weekday); weekday 1–7 |
| `period_holidays` | period_id, holiday_date, reason | Unique(period_id, holiday_date); ngày thuộc đợt |
| `period_participants` | period_id, student_id | Unique(period_id, student_id) |
| `internships` | participant_id, company_id, supervisor_id, lecturer_id?, position_name, company_department?, objectives, status, submitted_at?, company_confirmed_at?, approved_at?, started_at?, cancellation_reason?, approved_class_id?, approved_major_id?, academic_snapshot? | Unique participant_id; snapshot lớp/ngành/tên tại thời điểm duyệt |
| `assignment_history` | internship_id, assignment_role, old_user_id?, new_user_id, reason, effective_at, assigned_by | role LECTURER/COMPANY; chỉ thêm mới |
| `internship_plans` | internship_id, objectives, expected_results, planned_hours, status, submitted_at?, reviewed_by?, reviewed_at?, review_comment? | Unique internship_id; planned_hours ≥ required_hours khi gửi |

Không lưu thêm `student_id/period_id` trên `internships` để tránh lệch với `period_participants`. Các truy vấn đi qua participant. `supervisor_id` phải thuộc `company_id`; `lecturer_id` bắt buộc từ APPROVED trở đi. Snapshot học vụ lưu mã/tên lớp/ngành/khoa tại thời điểm duyệt, không dùng tên hiện tại để nhóm thống kê lịch sử.

`completion_policy` có cấu trúc được kiểm tra, ví dụ `{requireAllLogs:true, requireAllTasks:true, requireApprovedReport:true, requireAtLeastOneTask:true}`; `alert_policy` chứa các ngưỡng đã nêu trong SRS. Không cho JSON tùy ý hoặc công thức thực thi.

## 5. Thu thập dữ liệu

| Bảng | Trường nghiệp vụ | Ràng buộc |
| --- | --- | --- |
| `internship_tasks` | internship_id, assigned_by, title, description, priority, deadline, status, result_text?, submitted_at?, reviewed_at?, review_comment?, cancellation_reason? | priority LOW/MEDIUM/HIGH; assigned_by là GV/DN được giao tại lúc tạo |
| `internship_logs` | internship_id, log_date, content, working_hours, achieved_results, difficulties?, status, submitted_at?, reviewed_by?, reviewed_at?, review_comment? | Unique(internship_id, log_date); 0 < hours ≤ max_daily_hours của đợt |
| `log_technologies` | log_id, technology_name | Unique(log_id, technology_name chuẩn hóa); danh sách công nghệ có cấu trúc |
| `internship_reports` | internship_id, title, summary, completed_work, skills_gained, difficulties?, lessons_learned, report_attachment_id?, status, submitted_at?, reviewed_by?, reviewed_at?, review_comment? | Unique internship_id; tệp PDF bắt buộc khi gửi |
| `attachments` | internship_id, log_id?, task_id?, report_id?, uploaded_by, object_key, original_name, content_type, size_bytes, checksum, status, expires_at? | Unique object_key; status QUARANTINED/READY/REJECTED; tối đa một đối tượng con |
| `student_feedback` | internship_id, environment_rating, relevance_rating, knowledge_application_rating, mentoring_rating, comments?, submitted_at? | Unique internship_id; mỗi rating 1–5; chỉ sửa trước khi gửi |

Một tệp có thể được upload ở trạng thái chưa liên kết, nhưng đã gắn `internship_id`; tệp chưa dùng được dọn sau 24 giờ. Khi gắn vào log/task/report, service kiểm tra cùng internship và READY. `report_attachment_id` phải trỏ đến attachment của chính báo cáo, được gắn trước khi gửi trong giao dịch. CHECK num_nonnulls(log_id, task_id, report_id) ≤ 1, với FK tới ba bảng; ứng dụng hoặc trigger kiểm tra hồ sơ cha nhất quán. Không dùng `entity_type/entity_id` cho liên kết tệp vì sẽ mất FK.

Khi thay người giao nhiệm vụ, admin chuyển quyền xử lý các nhiệm vụ chưa DONE/CANCELED sang người hướng dẫn mới cùng vai trò, ghi audit; giữ `created_by` để bảo toàn người tạo. Không giao lại nhiệm vụ đã kết thúc.

## 6. Đánh giá và kết quả

| Bảng | Trường nghiệp vụ | Ràng buộc |
| --- | --- | --- |
| `evaluation_templates` | code, name, version_number, evaluator_type, status | Unique(code, version_number); source LECTURER/COMPANY; DRAFT/PUBLISHED |
| `evaluation_criteria` | template_id, code, name, weight, sort_order | Unique(template_id, code); 0 < weight ≤ 100 |
| `period_evaluation_policies` | period_id, evaluator_type, template_id, source_weight | Unique(period_id, evaluator_type); hai nguồn tổng 100 |
| `evaluations` | internship_id, policy_id | Unique(internship_id, policy_id); policy thuộc đúng đợt |
| `evaluation_revisions` | evaluation_id, revision_number, evaluator_id, status, total_score?, comments?, submitted_at?, return_reason?, correction_id? | Unique(evaluation_id, revision_number); tối đa một DRAFT/evaluation |
| `evaluation_details` | revision_id, criterion_id, score, comment? | Unique(revision_id, criterion_id); 0 ≤ score ≤ 10 |
| `review_decisions` | internship_id, correction_id?, reviewer_id, outcome, comment, source_snapshot, created_at | Chỉ thêm mới; lưu quyết định GV và version dữ liệu đã xét |
| `internship_results` | internship_id, decision_id, result_version, outcome, final_score?, conditions_snapshot, reviewed_by, review_comment, published_by, published_at, supersedes_id? | Unique decision_id; unique(internship_id, result_version); outcome COMPLETED/INCOMPLETE; bất biến |
| `result_evaluations` | result_id, revision_id, source_weight_snapshot | Một revision mỗi nguồn/kết quả; giữ đúng điểm đã dùng |
| `result_corrections` | internship_id, result_id, reason, status, opened_by, closed_at?, replacement_result_id? | Một OPEN/internship qua partial unique index; OPEN/PUBLISHED/CANCELED |
| `correction_assignees` | correction_id, evaluator_type, evaluator_id | Unique(correction_id, evaluator_type); lưu đúng nguồn/người được phép sửa |

Quan hệ `evaluation_revisions.correction_id` trỏ đến `result_corrections`. Khi admin trả lại, bản SUBMITTED cũ giữ nguyên, tạo revision DRAFT mới với lý do yêu cầu sửa và bản sao điểm; không đổi trạng thái bản cũ. Có thể thêm `supersedes_revision_id` để liên kết rõ phiên bản thay thế. Tại lần công bố, service phải lấy revision SUBMITTED mới nhất được yêu cầu, từ chối nếu đang có bản DRAFT chưa nộp.

`review_decisions.source_snapshot` chứa version hồ sơ, ID revision đánh giá, snapshot điều kiện và ID kết quả hiện hành nếu đính chính. Mỗi lần GV xét lại tạo decision mới; khi công bố, tính lại và so sánh snapshot, khác thì trả 409 yêu cầu GV xét lại. `result_corrections.result_id` phải thuộc cùng internship và là kết quả hiện hành lúc mở; các nguồn yêu cầu sửa được suy ra từ `correction_assignees`, không lưu hai danh sách có thể lệch.

Kiểm tra trong giao dịch khi công bố template: tổng trọng số tiêu chí đúng 100; template có ít nhất một tiêu chí. Khi mở đợt: đủ hai chính sách cùng loại evaluator với template, tổng source_weight 100. Khi gửi đánh giá: criterion thuộc template của policy, đủ mọi criterion, không thừa; evaluator đúng nguồn và đúng phân công hiện hành (hoặc được chỉ định trong correction).

`conditions_snapshot` ghi giờ yêu cầu/thực tế, số nhật ký kỳ vọng/được duyệt, nhiệm vụ, trạng thái báo cáo, các điều kiện thiếu và chính sách áp dụng. Kết quả hiện hành là result_version lớn nhất đã công bố; không thêm cờ `is_current` có nguy cơ lệch. Mọi result cũ và revision điểm đã gửi đều không cập nhật/xóa.

## 7. Thông báo và kiểm toán

| Bảng | Trường nghiệp vụ | Ràng buộc |
| --- | --- | --- |
| `notifications` | user_id, type, title, content, resource_type, resource_id, read_at? | Chỉ người nhận đọc/đánh dấu; liên kết không thay thế kiểm tra quyền tài nguyên |
| `audit_logs` | actor_id, action, entity_type, entity_id, metadata, request_id, occurred_at | Chỉ thêm mới; metadata chỉ chứa trường cần truy vết và lý do |

Audit có thể tham chiếu entity bằng type/id vì là bản ghi lịch sử không sở hữu đối tượng. Điểm sửa cần lưu ID revision trước/sau; cập nhật nội dung nhật ký cần lưu các trường thay đổi trong audit để truy vết, giới hạn quyền đọc admin.

## 8. Index và tính nhất quán

- Index mọi FK được dùng join/lọc; thêm `(period_id, student_id)` ở participants, `(status, lecturer_id)` và `(supervisor_id, status)` ở internships.
- Logs `(internship_id, status, log_date)`; tasks `(internship_id, status, deadline)`; results `(internship_id, result_version DESC)`; notifications `(user_id, read_at, created_at DESC)`; audit `(entity_type, entity_id, occurred_at DESC)`.
- Refresh token có unique index token_hash; bảng đánh giá có index `(evaluation_id, revision_number DESC)`.
- Duyệt hồ sơ: khóa hàng student trước, kiểm tra mọi hồ sơ đã duyệt không hủy giao ngày, rồi đổi trạng thái. Chỉ kiểm tra ở giao diện là không đủ.
- Công bố kết quả: khóa internship, xác minh `version`, trạng thái, revision và điều kiện rồi tạo result/audit/notification trong một transaction.
- Khi sửa nhật ký/nhiệm vụ/đánh giá phải khóa hoặc kiểm tra version hồ sơ cha để không vượt qua thời điểm hồ sơ chuyển UNDER_REVIEW hay công bố.
- CHECK không xử lý được tổng trọng số qua nhiều hàng; thực hiện tại ranh giới publish/open trong service transaction, không tuyên bố rằng CHECK một hàng đảm bảo được tổng.

## 9. Bộ tiêu chí khởi tạo đề xuất

Hai nguồn có thể dùng bộ giống nhau ở phiên bản đầu; vẫn là hai template/policy độc lập.

| Mã | Tiêu chí | Trọng số |
| --- | --- | --- |
| KNOWLEDGE | Kiến thức chuyên môn | 25% |
| TECHNICAL | Kỹ năng chuyên môn | 25% |
| COMMUNICATION | Giao tiếp | 15% |
| RESPONSIBILITY | Trách nhiệm | 15% |
| PROBLEM_SOLVING | Giải quyết vấn đề | 10% |
| DISCIPLINE | Kỷ luật và thái độ | 10% |

Không gắn tiêu chí đã dùng với template mới bằng cách sửa FK. Tạo bản sao và tăng version khi đổi tiêu chí/trọng số.
