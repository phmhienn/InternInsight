# Danh sách REST API InternInsight

## 1. Quy ước chung

Base path `/api/v1`. JSON dùng camelCase, ID UUID, thời điểm ISO 8601 có offset, ngày `YYYY-MM-DD`. Phân trang `page=0&size=20`, tối đa 100, sort chỉ cho phép trường được khai báo. Mọi filter được kết hợp với phạm vi quyền server, không dùng filter thay thế quyền.

Ký hiệu: A = ADMIN, S = STUDENT, L = LECTURER, C = COMPANY, * = đã đăng nhập. “Được giao” luôn chỉ phân công hiện tại. Endpoint có role phù hợp vẫn phải kiểm tra đối tượng và trạng thái theo SRS.

POST tạo mới trả 201 và Location; GET/PATCH/chuyển trạng thái trả 200 với dữ liệu mới; DELETE hoặc logout trả 204. Body update và hành động chuyển trạng thái phải có `version` hiện tại, trừ tạo mới, auth và đánh dấu thông báo. Không cho client truyền điểm tổng, actor ID, student ID của chủ nhật ký hoặc `status` tùy ý.

Danh sách trả dạng:

```json
{
  "items": [],
  "page": 0,
  "size": 20,
  "totalElements": 0,
  "totalPages": 0
}
```

Lỗi trả `application/problem+json`, ví dụ:

```json
{
  "type": "urn:interninsight:invalid-state-transition",
  "title": "Không thể gửi nhật ký ở trạng thái hiện tại",
  "status": 409,
  "code": "INVALID_STATE_TRANSITION",
  "traceId": "request-id",
  "errors": [{"field": "status", "message": "Nhật ký đã được xác nhận"}]
}
```

| HTTP | Ý nghĩa |
| --- | --- |
| 400 | JSON/kiểu dữ liệu/field không hợp lệ |
| 401 | Thiếu/hết hạn/đã thu hồi phiên |
| 403 | Được xem đối tượng nhưng không có quyền thao tác |
| 404 | Không tồn tại hoặc ngoài phạm vi truy cập |
| 409 | Trùng dữ liệu, version cũ, trạng thái xung đột |
| 413 | Tệp vượt giới hạn |
| 415 | Loại tệp không hỗ trợ |
| 422 | Không thỏa quy tắc nghiệp vụ, ví dụ tổng trọng số sai |
| 429 | Vượt giới hạn request/đăng nhập |

Các POST hành động lặp lại với version cũ trả 409; không tạo thông báo/kết quả mới. Request công bố có khóa duy nhất `(internshipId, resultVersion)` để ngăn công bố trùng. Client tải lại khi 409, không tự ghi đè.

## 2. Xác thực và tài khoản

| Method | Path | Quyền | Dữ liệu/hành vi |
| --- | --- | --- | --- |
| POST | `/auth/login` | Công khai | username, password; accessToken, expiresIn, user; set refresh cookie |
| GET | `/auth/csrf` | Cùng origin | Cấp CSRF token cho refresh/logout; không trả refresh token |
| POST | `/auth/refresh` | Cookie + CSRF | Quay vòng refresh, trả access token mới |
| POST | `/auth/logout` | Cookie + CSRF | Thu hồi phiên và xóa cookie |
| GET | `/me` | * | Hồ sơ, vai trò và mustChangePassword |
| PATCH | `/me` | * | fullName, phone, version; không tự đổi role/mã SV |
| POST | `/me/change-password` | * | currentPassword, newPassword; thu hồi mọi phiên, đăng nhập lại |
| GET/POST | `/users` | A | Lọc role/active/search; tạo user kèm profile đúng vai trò |
| GET/PATCH | `/users/{id}` | A | Cập nhật hồ sơ, không sửa role có lịch sử |
| POST | `/users/{id}/set-active` | A | active, reason, version; khóa phải thu hồi phiên |
| POST | `/users/{id}/reset-password` | A | Mật khẩu tạm, buộc đổi; không trả lại trong danh sách user |

Tài khoản bắt buộc đổi mật khẩu chỉ được dùng `/me`, đổi mật khẩu và logout; các API khác từ chối cho đến khi đổi xong. Mật khẩu tạm phải chuyển cho người dùng bằng kênh được đơn vị vận hành chấp thuận, không có chức năng gửi email trong bản đầu.

## 3. Danh mục

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| GET | `/departments`, `/majors`, `/classes`, `/companies` | * | Danh mục tối thiểu, phân trang; không chứa điểm/hồ sơ SV |
| POST | Các collection trên | A | Tạo danh mục |
| GET | Các collection trên `/{id}` | * | Chi tiết danh mục công khai nội bộ |
| PATCH | Các collection trên `/{id}` | A | Sửa tên/thông tin hoặc active, không xóa dữ liệu đã dùng |
| GET | `/students`, `/lecturers`, `/company-supervisors` | A | Danh sách quản trị |
| GET | `/companies/{id}/supervisors` | A,S | A xem đầy đủ; S chỉ tên/vị trí/ID người còn hoạt động để đăng ký |

Người dùng L/C xem sinh viên qua `/internships`, không có endpoint duyệt toàn bộ hồ sơ sinh viên trường. Company supervisor được tạo qua `/users` với companyId; sinh viên với classId; giảng viên với departmentId.

## 4. Đợt và danh sách tham gia

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| GET | `/periods` | * | A xem mọi đợt; S qua participant; L/C qua hồ sơ được giao |
| POST | `/periods` | A | Tạo DRAFT cùng lịch, chính sách hoàn thành/cảnh báo |
| GET/PATCH | `/periods/{id}` | Xem theo phạm vi / A sửa | Chỉ sửa cấu hình trước OPEN |
| GET/POST | `/periods/{id}/participants` | A | Thêm bằng studentIds, lỗi thì rollback cả batch |
| DELETE | `/periods/{id}/participants/{studentId}` | A | Chỉ khi chưa có hồ sơ, trước RUNNING |
| POST | `/periods/{id}/open` | A | Kiểm tra lịch, policy, participants; đóng băng cấu hình |
| POST | `/periods/{id}/extend-registration` | A | registrationEnd, reason, version; trước startDate, còn OPEN |
| POST | `/periods/{id}/start` | A | Đủ ngày bắt đầu, OPEN → RUNNING |
| POST | `/periods/{id}/close` | A | Hết ngày kết thúc, tất cả hồ sơ có kết quả/hủy |

## 5. Đăng ký và phân công

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| GET | `/internships` | * | Lọc periodId, status, companyId, majorId; luôn scope theo người gọi |
| POST | `/internships` | S | periodId, companyId, supervisorId, positionName, objectives; SV từ token |
| GET | `/internships/{id}` | * theo hồ sơ | Thông tin phù hợp vai trò, không lộ điểm chưa công bố |
| PATCH | `/internships/{id}` | S chủ hồ sơ | Chỉ DRAFT/RETURNED; version |
| POST | `/internships/{id}/submit` | S | Kiểm tra hạn, participant và dữ liệu |
| POST | `/internships/{id}/company-confirm` | C được giao | Xác nhận tiếp nhận |
| POST | `/internships/{id}/return` | C hoặc A | C từ SUBMITTED, A từ COMPANY_CONFIRMED; reason |
| POST | `/internships/{id}/assignments` | A | lecturerId/supervisorId, reason, version; giữ công ty sau duyệt |
| GET | `/internships/{id}/assignments` | A,L,C,S theo hồ sơ | Lịch sử phân công, không cấp quyền cho người cũ |
| POST | `/internships/{id}/approve` | A | Khóa theo SV, kiểm tra trùng lịch, chụp học vụ |
| POST | `/internships/{id}/start` | S | Kế hoạch APPROVED, đợt RUNNING và trong thời gian |
| POST | `/internships/{id}/cancel` | A hoặc S giới hạn | reason; S chỉ DRAFT/RETURNED, chưa công bố |
| POST | `/internships/{id}/begin-review` | L được giao | Hết thời gian, không có dữ liệu chờ duyệt; ACTIVE → UNDER_REVIEW |
| POST | `/internships/{id}/resume` | A | UNDER_REVIEW → ACTIVE trước công bố, reason |

Phân công đổi supervisor trước duyệt sẽ hủy xác nhận tiếp nhận trước đó và đưa hồ sơ về SUBMITTED để xác nhận lại. Thay supervisor sau duyệt cùng công ty không hủy trạng thái thực tập, nhưng phải có xác nhận admin về việc tiếp quản và audit. Quyền duyệt nhiệm vụ chưa kết thúc được chuyển theo quy tắc DB.

## 6. Kế hoạch, nhật ký và nhiệm vụ

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| GET/PUT | `/internships/{id}/plan` | Xem theo hồ sơ / S sửa | PUT tạo hoặc thay nội dung DRAFT/RETURNED; tạo lần đầu version=0 |
| POST | `/internships/{id}/plan/submit` | S | objectives, expectedResults, plannedHours đã đủ |
| POST | `/internships/{id}/plan/approve` | L được giao | Duyệt kế hoạch |
| POST | `/internships/{id}/plan/return` | L được giao | reason bắt buộc |
| GET/POST | `/internships/{id}/logs` | Xem theo hồ sơ / S tạo | Lọc from, to, status |
| GET/PATCH | `/logs/{id}` | Xem theo hồ sơ / S sửa | S sửa DRAFT/RETURNED |
| POST | `/logs/{id}/submit` | S chủ hồ sơ | Kiểm tra ngày/giờ, version, tệp |
| POST | `/logs/{id}/approve` | C được giao | Chỉ SUBMITTED |
| POST | `/logs/{id}/return` | C được giao | reason, version |
| GET/POST | `/internships/{id}/tasks` | Xem theo hồ sơ / L,C tạo | Lọc status, overdue, priority |
| GET/PATCH | `/tasks/{id}` | Xem theo hồ sơ / người giao sửa | Người giao chỉ sửa nội dung trước SUBMITTED/DONE |
| POST | `/tasks/{id}/start` | S chủ hồ sơ | TODO/RETURNED → IN_PROGRESS |
| POST | `/tasks/{id}/submit` | S chủ hồ sơ | resultText, attachmentIds, version |
| POST | `/tasks/{id}/approve` | Người giao hiện tại | SUBMITTED → DONE |
| POST | `/tasks/{id}/return` | Người giao hiện tại | reason; SUBMITTED → RETURNED |
| POST | `/tasks/{id}/cancel` | Người giao hiện tại | reason; chưa SUBMITTED/DONE |
| GET | `/internships/{id}/progress` | Theo hồ sơ | Giờ, nhiệm vụ, nhật ký và ngày tính; không có điểm chưa công bố |

Ví dụ tạo nhật ký:

```json
{
  "logDate": "2026-11-30",
  "content": "Xây dựng API quản lý nhiệm vụ",
  "technologies": ["Java", "Spring Boot", "PostgreSQL"],
  "workingHours": 8,
  "achievedResults": "Hoàn thành API và kiểm thử phân quyền",
  "difficulties": "Cần tối ưu truy vấn danh sách",
  "attachmentIds": []
}
```

Request gửi nhật ký: `{"version": 2}`. Response có `status: "SUBMITTED"`, version mới, submittedAt; server không cộng giờ được xác nhận cho đến khi approve.

## 7. Tệp, báo cáo và phản hồi

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| POST | `/internships/{id}/attachments` | S chủ hồ sơ | multipart file; 201 trả id/status QUARANTINED |
| GET | `/attachments/{id}` | Theo quyền đối tượng cha | Metadata/trạng thái quét; tệp chưa liên kết chỉ uploader/A xem |
| GET | `/attachments/{id}/download` | Theo quyền đối tượng cha | READY, private stream; 409 nếu đang quét |
| DELETE | `/attachments/{id}` | Uploader | Chỉ tệp chưa gửi/chưa tham chiếu, không xóa lịch sử |
| GET/PUT | `/internships/{id}/report` | S,L,A; C chỉ APPROVED / S sửa | Một báo cáo/hồ sơ, sửa DRAFT/RETURNED |
| POST | `/internships/{id}/report/submit` | S | Có tệp PDF READY và đủ trường |
| POST | `/internships/{id}/report/approve` | L được giao | Chỉ SUBMITTED |
| POST | `/internships/{id}/report/return` | L được giao | reason |
| GET/PUT | `/internships/{id}/feedback` | S chủ hồ sơ hoặc A xem / S sửa | ACTIVE đến trước đóng đợt, chưa gửi mới sửa |
| POST | `/internships/{id}/feedback/submit` | S | Đủ bốn rating 1–5; gửi một lần |

Tệp của báo cáo chưa APPROVED không được DN xem, kể cả truy cập trực tiếp download. Nhật ký DRAFT/RETURNED chỉ SV chủ hồ sơ và A xem; GV/DN xem khi SUBMITTED/APPROVED. Danh sách và số lượng phải dùng cùng điều kiện hiển thị này.

## 8. Tiêu chí, đánh giá và công bố

| Method | Path | Quyền | Ghi chú |
| --- | --- | --- | --- |
| GET/POST | `/evaluation-templates` | A | Lọc nguồn, mã, trạng thái; POST tạo DRAFT |
| GET/PATCH | `/evaluation-templates/{id}` | A | PATCH DRAFT bao gồm danh sách tiêu chí có ID ổn định |
| POST | `/evaluation-templates/{id}/publish` | A | Tổng tiêu chí 100%, bất biến sau đó |
| GET/PUT | `/periods/{id}/evaluation-policies` | A; L,C đọc bản gắn với mình | PUT đủ hai nguồn trước OPEN, tổng 100% |
| GET | `/internships/{id}/evaluation-form` | L,C được giao | Trả đúng template/sourceWeight cho người gọi |
| GET/PUT | `/internships/{id}/my-evaluation` | L,C được giao | Đọc/soạn revision của mình, không đọc nguồn còn lại |
| POST | `/internships/{id}/my-evaluation/submit` | L,C được giao | Kiểm tra và khóa revision; tự tính điểm |
| GET | `/internships/{id}/evaluations` | A; S,L,C sau công bố | A xem quá trình; người khác chỉ thấy revision thuộc kết quả công bố |
| POST | `/evaluations/{id}/return` | A | Trước công bố; reason, version; tạo revision mới |
| GET | `/internships/{id}/completion-check` | A,L được giao | Điều kiện đạt/thiếu và điểm dự kiến, không công bố cho SV |
| POST | `/internships/{id}/review-decisions` | L được giao | outcome, comment, version; tạo quyết định bất biến, trả decisionId và snapshot |
| POST | `/internships/{id}/results/publish` | A | version, decisionId; tính lại, so snapshot, tạo resultVersion |
| GET | `/internships/{id}/results` | Theo hồ sơ | Lịch sử các bản đã công bố |
| GET | `/internships/{id}/results/{resultVersion}` | Theo hồ sơ | Điểm, trọng số, điều kiện và người công bố bản đó |
| POST | `/internships/{id}/corrections` | A | reason, sourceTypes, chỉ định evaluator hiện hành; một OPEN |
| GET | `/internships/{id}/corrections` | A,L và evaluator được chỉ định | Lịch sử xử lý đính chính |
| POST | `/corrections/{id}/cancel` | A | reason, version; giữ bản kết quả cũ |

Khi correction OPEN, API `my-evaluation` làm việc với revision thuộc correction; review-decisions và results/publish phải nhận thêm correctionId. Chỉ evaluator được chỉ định mới sửa; kết quả cũ tiếp tục hiển thị đến khi công bố bản mới. Phiên bản đã gửi trước đó chỉ đọc. Luồng đính chính cho phép sửa điểm, xét lại và công bố cả khi đợt CLOSED; các tài nguyên khác vẫn bị khóa. Người đánh giá được chỉ định và GV hiện hành tiếp tục có quyền giới hạn cho correction, không được sửa điểm nguồn không được yêu cầu.

Ví dụ body soạn đánh giá:

```json
{
  "version": 1,
  "comments": "Chủ động và có tiến bộ trong xử lý dữ liệu",
  "details": [
    {"criterionId": "uuid-criterion-knowledge", "score": 8, "comment": "Nắm vững nền tảng"},
    {"criterionId": "uuid-criterion-technical", "score": 9, "comment": "Thực hiện tốt nhiệm vụ"}
  ]
}
```

Các ID trong ví dụ là ký hiệu minh họa, khi gọi API phải dùng UUID thật và đầy đủ mọi tiêu chí của template; ví dụ hai dòng không đủ cho bộ mẫu sáu tiêu chí.

## 9. Dashboard, export, thông báo và audit

| Method | Path | Quyền | Bộ lọc/kết quả |
| --- | --- | --- | --- |
| GET | `/analytics/overview` | * | periodId bắt buộc; majorId/companyId tùy chọn; theo scope |
| GET | `/analytics/companies` | A,L,C | periodId, majorId; C chỉ công ty và hồ sơ được giao |
| GET | `/analytics/skills` | A,L,C | periodId, templateId; trả số mẫu, không trộn template |
| GET | `/analytics/trends` | A,L | periodIds, majorId; nêu rõ độ tương đương chính sách |
| GET | `/analytics/alerts` | * | periodId, type; phân trang, rule/threshold/asOf |
| GET | `/exports/summary` | A,L,C | periodId, majorId?, companyId?, format=csv/xlsx; đúng scope |
| GET | `/internships/{id}/exports/result` | Theo hồ sơ | resultVersion tùy chọn, format=pdf; chỉ bản đã công bố |
| GET | `/notifications` | * | unreadOnly, phân trang; chỉ của người gọi |
| POST | `/notifications/{id}/read` | Người nhận | Lặp lại không lỗi, không cần version |
| GET | `/audit-logs` | A | actorId, entityType, entityId, from, to; phân trang |

PDF kết quả là báo cáo server tổng hợp; khác với tệp báo cáo cá nhân do SV nộp. Chưa có endpoint AI/ML, chat hoặc gửi email.

Ví dụ phản hồi progress:

```json
{
  "asOf": "2026-11-30T10:00:00+07:00",
  "hours": {"approved": 120, "required": 320, "percent": 37.5},
  "tasks": {"done": 6, "totalNonCanceled": 10, "percent": 60},
  "logs": {"expectedToDate": 18, "approved": 15, "pending": 1, "missing": 2},
  "alerts": [{"code": "OVERDUE_TASK", "count": 1}]
}
```

## 10. Mức độ hoàn thiện hợp đồng

Tài liệu này là danh sách REST API và hợp đồng trọng tâm, chưa phải OpenAPI đầy đủ có schema cho mọi DTO. Trước khi code từng module cần chuyển các endpoint tương ứng thành OpenAPI, định nghĩa required/nullable/maxLength/enum và ví dụ lỗi; không suy ra endpoint mới để bỏ qua trạng thái đã thiết kế.
