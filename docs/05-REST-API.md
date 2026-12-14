# REST API cho dữ liệu thử nghiệm

Dùng [OpenAPI 0.7.1](phase-7/openapi.json) để tra đường dẫn đang triển khai. Tài liệu sau mô tả thiết kế và các quy tắc nghiệp vụ.

Base path `/api/v1`; JSON camelCase; UUID; timestamp ISO 8601 có offset, experimentDate dạng YYYY-MM-DD. Mọi endpoint yêu cầu phiên hợp lệ trừ login và cấp CSRF token. Role chỉ là điều kiện đầu, luôn kiểm tra liên kết hồ sơ và quyền thao tác.

## 1. Quy ước

- A = ADMIN, P = PARTICIPANT đúng tài khoản liên kết. GET collection cũng áp dụng scope; không dùng participantId do client truyền để cấp quyền.
- Tạo mới trả 201; thao tác enqueue trả 202 với runId/status; đọc/sửa 200; logout/xóa draft 204. Phân trang page=0, size=20, max=100; trường sort/filter có allowlist.
- PATCH metadata/profile draft có `version`. Object bất biến không có PATCH. Hành động có `Idempotency-Key` theo actor + route + session; cùng key khác body trả 409.
- Quyền ngoài phạm vi trả 404, hành động không được phép trên tài nguyên đã xem được trả 403. 409 cho version/state/idempotency conflict; 422 cho thiếu điều kiện nghiệp vụ; 413 cho quá dung lượng; 415 cho loại tệp; 429 cho quota/rate limit.
- Lỗi dạng Problem Details gồm type, title, status, code, traceId, errors; không trả stack trace hay đường dẫn máy chủ.

```json
{
  "type": "urn:trial-data:metadata-required",
  "title": "Cần xác nhận thời gian bắt đầu phiên",
  "status": 422,
  "code": "METADATA_REQUIRED",
  "traceId": "request-id",
  "errors": [{"field": "startedAt", "message": "CSV chỉ có giờ, chưa có ngày đầy đủ"}]
}
```

## 2. Tài khoản, người tham gia và lịch

| Method | Path | Quyền | Dữ liệu/hành vi |
| --- | --- | --- | --- |
| POST | `/auth/login` | Công khai | username/password; tạo server session cookie, không trả password_hash |
| GET | `/auth/csrf` | Cùng origin | CSRF token cho hành động thay đổi |
| POST | `/auth/logout` | Đã đăng nhập | Thu hồi phiên cookie |
| GET | `/me` | Tất cả | Role, linkedParticipant và quyền hiện hành |
| POST | `/me/change-password` | Tất cả | currentPassword/newPassword, thu hồi phiên cũ |
| GET/POST | `/users` | A | Cấp tài khoản, lọc role/active |
| PATCH | `/users/{id}` | A | Hồ sơ/active, version; khóa thu hồi phiên |
| POST | `/users/{id}/reset-password` | A | Mật khẩu tạm buộc đổi, audit |
| GET/POST | `/participants` | Theo scope / A tạo | participantCode, linkedUserId tùy chọn |
| GET/PATCH | `/participants/{id}` | Theo scope / A sửa | Không công khai định danh cá nhân |
| GET/POST | `/studies` | Theo scope / A tạo | Nghiên cứu/đợt; defaultTimezone |
| PATCH | `/studies/{id}` | A | Tên, trạng thái, múi giờ mặc định |
| POST | `/studies/{id}/start` | A | DRAFT → RUNNING; có profile cơ bản và cấu hình hợp lệ |
| POST | `/studies/{id}/close` | A | RUNNING → CLOSED; ngừng nhận dữ liệu mới, không xóa job/lịch sử |
| POST | `/studies/{id}/reopen` | A | CLOSED → RUNNING, reason và version |
| GET/PUT | `/studies/{id}/analysis-policies` | A | Default profile PUBLISHED và autoAnalyze riêng cho FOCUS/SLEEP |
| GET/POST | `/studies/{id}/participants` | P,A đọc theo phạm vi / A ghi | Người tham gia chỉ thấy hồ sơ của mình. Quản trị viên ghi danh người tham gia |
| GET/PUT | `/enrollments/{id}/schedule` | Theo scope / A ghi | Danh sách ngày, loại, expectedCount; PUT kèm version lịch |
| GET | `/calendar` | Theo scope | studyId, participantId, from, to; ngày và trạng thái các phiên/lịch yêu cầu |

## 3. Phiên đo

| Method | Path | Quyền | Dữ liệu/hành vi |
| --- | --- | --- | --- |
| GET/POST | `/sessions` | P,A theo scope | Lọc studyId/participantId/experimentDate/type; tạo phiên |
| GET | `/sessions/{id}` | Theo scope | Metadata hiện hành, dataset đang chọn, QC/run, cờ stale |
| PATCH | `/sessions/{id}/metadata` | P,A | version, fields, changeReason; tạo session_revision mới |
| GET | `/sessions/{id}/revisions` | Theo scope | Lịch sử metadata |
| POST | `/sessions/{id}/archive` | A | reason; ẩn khỏi xu hướng mặc định, không xóa dữ liệu |
| POST | `/sessions/{id}/quarantine` | A | reason, version; ẩn với participant, hủy job liên quan chưa hoàn tất |
| GET | `/sessions/{id}/datasets` | Theo scope | Các bản CSV, uploader, hash, trạng thái |
| POST | `/sessions/{id}/select-dataset` | P,A | datasetId, version, reason; không đổi nội dung CSV |

Ví dụ tạo phiên upload thay:

```json
{
  "studyId": "<uuid>",
  "participantId": "<uuid>",
  "sessionType": "SLEEP",
  "experimentDate": "2026-10-29",
  "timezone": "Asia/Ho_Chi_Minh",
  "startedAt": "2026-10-29T22:57:28.043+07:00",
  "endedAt": "2026-10-30T05:59:47.066+07:00",
  "deviceModel": null,
  "samplingRateHz": null,
  "audio": {"condition": "SOUND", "tracks": [], "actualPlaybackSeconds": null}
}
```

Giá trị <uuid> là ký hiệu, không phải ID hợp lệ. `uploadedBy` lấy từ phiên xác thực, không cho client mạo danh. Các thời điểm ví dụ suy theo tên tệp/giờ mẫu, người upload phải xác nhận ngày và múi giờ.

Không sửa study/participant/loại phiên sau khi có upload. Phát hiện sai người: admin cách ly phiên khỏi truy cập thông thường, ghi audit, tạo phiên đúng và upload lại có kiểm tra quyền; không chuyển object qua người khác bằng PATCH. `archive` không tự là thao tác cách ly; cần endpoint quản trị `POST /sessions/{id}/quarantine` với reason để ẩn cả quyền participant cho đến khi xử lý.

Tạo/upload/sửa metadata chỉ khi study RUNNING. CLOSED vẫn cho xem/xuất và admin yêu cầu check/analyze trên dataset/revision có sẵn; participant chỉ xem/xuất khi CLOSED. PATCH study không được tự đổi trạng thái bỏ qua các action start/close/reopen. Archive chỉ cho đọc lịch sử/xuất lịch sử, không tạo input mới; quarantine mặc định không có nút tự mở lại, admin xử lý bằng phiên mới đúng người có audit.

## 4. Upload resumable và ảnh

| Method | Path | Quyền | Hành vi |
| --- | --- | --- | --- |
| POST | `/sessions/{id}/uploads` | P,A | purpose RAW/REFERENCE, filename, byteSize, mediaType, schemaVersion, expectedSha256 tùy chọn |
| GET | `/uploads/{id}` | Theo scope và quyền upload | Status, expiresAt, partSize, danh sách part thực nhận phía storage |
| POST | `/uploads/{id}/part-urls` | Theo scope và quyền upload | partNumbers hợp lệ, trả URL có hạn cho đúng part |
| POST | `/uploads/{id}/complete` | Theo scope và quyền upload | API tự đối chiếu storage; idempotent; trả datasetId/qcRunId nếu RAW |
| POST | `/uploads/{id}/abort` | Theo scope và quyền upload | Abort upload chưa complete; reason |
| GET | `/files/{id}` | Theo scope file/session | Metadata, SHA khi đã verify; không lộ bucket/key nội bộ |
| GET | `/files/{id}/download` | P,A | Stream có quyền tại thời điểm tải, ghi audit |
| POST | `/sessions/{id}/references` | P,A | Gắn ảnh READY/ghi chú, referenceDate, số liệu ứng dụng khai báo |
| GET | `/sessions/{id}/references` | Theo scope | Tách khỏi metric website tạo |

Với ảnh tham chiếu, có thể dùng cùng luồng multipart một part cho thống nhất. RAW complete tạo dataset VERIFYING và QC job tự động, không trả lời “phân tích thành công”. Nếu chưa rõ object đã complete do mất phản hồi, GET upload để reconcile trước khi gửi lại; không tạo dataset thứ hai.

Ảnh chỉ READY sau kiểm tra loại thật, kích thước/pixel và hash trong giới hạn 10 MiB; chưa READY không được gắn reference hay tải. Khi worker verify RAW thấy hash trùng cùng session, dataset mới thành DUPLICATE, GET dataset trả canonicalDatasetId; client chuyển sang bản canonical. Không thể hứa trả dataset cũ ngay tại complete khi server chưa tính hash. Các endpoint select/check/analyze resolve canonical, rồi vẫn áp dụng revision/profile và scope; input giống nhau không sinh phân tích trùng.

## 5. Check data và Analyze data

| Method | Path | Quyền | Hành vi |
| --- | --- | --- | --- |
| GET | `/analysis-profiles` | P,A đọc PUBLISHED | Các phương pháp khả dụng cho loại phiên; không chứa bí mật |
| POST/PATCH | `/analysis-profiles` hoặc `/{id}` | A | Tạo/sửa DRAFT, validate schema/config |
| POST | `/analysis-profiles/{id}/publish` | A | Đóng băng phiên bản, kiểm tra registry có thuật toán tương ứng |
| POST | `/datasets/{id}/check` | P,A | sessionRevisionId, profileId; tạo/trả QC run fingerprint |
| GET | `/runs/{id}` | Theo scope | Kind/status/stage/progress/attempt/đầu vào/cờ stale |
| GET | `/runs/{id}/qc-report` | Theo scope | Findings, counts, capabilities; 409 nếu chưa hoàn tất |
| POST | `/datasets/{id}/analyze` | P,A | qcRunId, profileId, sessionRevisionId; chỉ nhóm đủ capability |
| POST | `/runs/{id}/retry` | Theo loại job và scope hiện hành | FAILED do lỗi hạ tầng, reason; attempt mới cùng input |
| POST | `/runs/{id}/cancel` | Theo loại job và scope hiện hành | QUEUED/RUNNING; worker dừng/commit có kiểm tra token |
| GET | `/runs/{id}/results` | Theo scope | Chỉ run ANALYSIS SUCCEEDED, metric và provenance |
| GET | `/runs/{id}/signal` | Theo scope | channel, axis, from, to, maxBuckets≤5000; artifact rút gọn |
| GET | `/runs/{id}/label-timeline` | Theo scope | Interval nhãn nếu đủ điều kiện, nếu không trả unavailable reason |

Complete upload tự gọi pipeline check→analyze theo profile đúng loại phiên đã chụp tại thời điểm enqueue nếu policy tự động bật (mặc định bật). Hai nút **Check data**/**Analyze data** vẫn có để kiểm tra lại sau khi bổ sung metadata/chọn profile; fingerprint ngăn bấm lặp tạo job trùng. Mỗi loại có profile mô tả cơ bản PUBLISHED được khởi tạo sẵn để chưa có mapping vẫn tự phân tích thống kê; chưa cấu hình policy thì dùng profile cơ bản đúng loại. Không yêu cầu phải có thuật toán score mới cho dùng website.

Bản CSV đầu tiên complete được chọn làm selectedDataset; bản thay thế được phân tích nhưng cần người có quyền bấm chọn để thay bản hiện hành. Khi chọn dataset mới hoặc sửa metadata, API đánh dấu selection kết quả trước là stale và tự enqueue QC→ANALYSIS theo chính sách hiện hành; các run cũ vẫn giữ nguyên. Một request metadata không thay trường có ảnh hưởng thì không tạo job trùng.

Quyền retry/cancel QC/ANALYSIS giống quyền yêu cầu check/analyze tại thời điểm thao tác, không cấp quyền chỉ vì là createdBy. EXPORT yêu cầu quyền export trên mọi input; người tạo hoặc admin mới hủy/retry job đó và vẫn phải thỏa scope/quarantine. Trạng thái run CANCELED vô hiệu attempt token trước khi trả thành công.

Request Analyze cùng dataset nhưng QC của metadata revision cũ bị 409 `STALE_QC`; không dùng report cũ cho input mới. Không có thuật toán score trong registry thì API không chấp nhận yêu cầu tạo score tùy ý.

Ví dụ phần kết quả:

```json
{
  "runId": "<uuid>",
  "reviewStatus": "UNREVIEWED",
  "metrics": [
    {"code": "raw_row_count", "value": 156825, "unit": "row", "status": "AVAILABLE"},
    {"code": "deep_focus_seconds", "value": null, "unit": "s", "status": "NOT_COMPUTABLE", "reasonCode": "LABEL_MAPPING_AND_TIMEBASE_REQUIRED"},
    {"code": "focus_score", "value": null, "unit": null, "status": "NOT_COMPUTABLE", "reasonCode": "SCORING_METHOD_UNDEFINED"}
  ],
  "provenance": {"datasetVersion": 1, "metadataRevision": 1, "profileVersion": 1},
  "limitations": ["Chưa xác định đơn vị ch1/ch2 và quy ước mã focus"]
}
```

Đây là hợp đồng minh họa theo số dòng đã khảo sát, chưa phải output của một website đã triển khai.

## 6. Review, lịch sử và báo cáo

| Method | Path | Quyền | Hành vi |
| --- | --- | --- | --- |
| POST | `/runs/{id}/reviews` | A | `decision` nhận ACCEPTED hoặc REJECTED, `reason` và `version` của phiên. Ghi thêm quyết định mới |
| GET | `/runs/{id}/reviews` | Theo scope | Lịch sử quyết định |
| POST | `/sessions/{id}/result-selections` | A | runId, version, reason; chỉ run đúng input đã ACCEPTED |
| GET | `/sessions/{id}/runs` | Theo scope | Lịch sử QC/phân tích và bản đang chọn |
| GET | `/analytics/dashboard` | Theo phạm vi tài khoản | Bắt buộc `studyId`, `from`, `to`. Lọc thêm `participantId`, `sessionType`, `condition`, `metricCode`. Trả `items`, `schedule`, `people` |
| GET | `/analytics/daily` | Theo scope | studyId, participantId, from, to, sessionType; chỉ run được chọn và không stale |
| GET | `/analytics/compare` | Theo scope | metricCode, runIds/date range, methodVersion; từ chối/đánh dấu không tương thích |
| POST | `/exports` | P,A | runIds tường minh, format csv/xlsx/pdf; tạo job EXPORT, trả 202 |
| GET | `/exports/{id}` | Người tạo còn quyền scope | Status và fileId khi hoàn tất |
| GET | `/exports` | Người tạo | Các yêu cầu còn quyền trong 50 lần gần nhất |
| GET | `/exports/{id}/download` | Người tạo còn quyền | Tệp và cờ `X-Report-Stale` |
| POST | `/exports/{id}/cancel` | Người tạo còn quyền | Cần lý do khi hủy tác vụ đang chờ hoặc đang chạy |
| GET | `/audit-logs` | A | Phân trang bằng `page` và `size`, mới nhất trước |

Export chọn run chưa review chỉ khi người dùng yêu cầu preview rõ ràng; đóng dấu “Chưa xác nhận”. Báo cáo chính thức cần ACCEPTED và selection hợp lệ tại thời điểm enqueue, lưu snapshot danh sách run/review/selection; worker và download kiểm tra lại quyền. Nếu quyền bị thu hồi, không xuất/tải dù job đã hoàn tất. Report lịch sử có input cũ phải được đánh dấu lịch sử, không tự thay bằng run mới.

Để xuất bản đã review trong lịch sử, request có `historical=true` và `asOf` theo ISO 8601 kèm múi giờ; server xác minh run từng được chọn với review ACCEPTED tại mốc snapshot được yêu cầu, gắn nhãn lịch sử và trạng thái review mới nhất. `preview=true` dùng khi chưa có bằng chứng xác nhận, không gọi là báo cáo chính thức. Nếu review/selection đổi sau enqueue, tệp xuất giữ snapshot và thời điểm, phản hồi tải trả thêm cờ không còn hiện hành; archive/quarantine/quyền luôn được kiểm tra theo trạng thái hiện tại.

Danh sách lỗi nghiệp vụ bổ sung: `UPLOAD_EXPIRED`, `SIZE_MISMATCH`, `CHECKSUM_MISMATCH`, `SCHEMA_MISMATCH`, `TIMEBASE_UNRESOLVED`, `STALE_QC`, `STALE_RESULT`, `PROFILE_NOT_PUBLISHED`, `METHOD_NOT_AVAILABLE`, `LEASE_LOST`, `INCOMPATIBLE_METRICS`.

Đối chiếu [OpenAPI 3.1](phase-2/openapi.yaml), [ví dụ yêu cầu và phản hồi](phase-2/examples.json) và [quy tắc chuyển trạng thái](10-PHASE-2.md). Đây là hợp đồng thiết kế. Khi triển khai cần kiểm thử quyền và chuyển trạng thái trên dịch vụ thật.
