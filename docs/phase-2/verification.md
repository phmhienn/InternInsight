# Biên bản kỹ thuật Phase 2 · 14/12/2026

Phạm vi gồm [bản mẫu cục bộ](../../prototype/index.html), [thiết kế TK-03 đến TK-10](../10-PHASE-2.md), DDL và hợp đồng. Codex chạy kiểm tra kỹ thuật trên dữ liệu giả lập. Chưa có buổi thử độc lập và chữ ký duyệt của đại diện người tham gia, nhân viên hay quản trị. Chưa đo hiệu năng, triển khai máy chủ hoặc nghiệm thu phân tích trên dữ liệu thật.

> Biên bản lịch sử. Giao diện mẫu đã chuyển về hai vai trò trong [Phase 7](../16-PHASE-7.md). Các lượt thử trước đây không thay thế nghiệm thu người dùng hiện tại.

## KT-03 · Đi thử theo vai trò

Cùng kịch bản trên trình duyệt ở hai vùng hiển thị. Khôi phục dữ liệu mẫu đầu mỗi lượt. Không tải lại trang giữa các bước. Ngày mặc định là 14/12/2026.

| Bước | Quan sát đối chiếu | 390 × 844 | 1366 × 900 |
| --- | --- | --- | --- |
| P01 tạo Focus, tiếp tục, dùng mẫu lỗi và nộp | Trước khi gửi thấy P01, ngày và Focus. Sau đó BLOCKED, dòng 1 thiếu ch2 và có nút nộp lại. | Đạt | Đạt |
| Nộp bản thay thế hợp lệ, chọn CSV và ghi lý do | Hiện đúng v2 trước xác nhận, giữ lịch sử v1. Còn thiếu giờ nên WARN, hiện 156.825 mẫu, chờ duyệt. | Đạt | Đạt |
| NV1 chọn P03 chưa có tài khoản, nộp Focus mẫu hợp lệ | Hiện P03, ngày, loại và người nộp NV1. Chi tiết không có nút duyệt hay xuất. | Đạt | Đạt |
| NV2 mở P01, chọn dòng 156.825 mẫu, chấp nhận, chọn chính thức và xem CSV | Hai bước đều yêu cầu lý do. Có NV2, ACCEPTED, 156825, nhãn hiện hành và SCORING_METHOD_UNDEFINED. | Đạt | Đạt |
| Quản trị thu hồi phân công P01 của NV1, chuyển lại NV1 | Nhật ký có sự kiện thu hồi. Danh sách của NV1 chỉ còn P03. | Đạt | Đạt |

Bổ sung trên máy tính, Focus 14/12 cho bản xem trước XLSX và PDF có nhãn chưa xác nhận. Sửa model Focus 13/12 tạo r2 chờ duyệt. PDF của r1 được đánh dấu lịch sử. Mục So sánh tách phương pháp, có ngày thiếu và số phiên. Chỉ kiểm tra màn hình xem trước, chưa kiểm tra tệp PDF đã in hoặc XLSX nhị phân.

Lỗi đã sửa và thử lại gồm thanh điều hướng tràn màn hình nhỏ, hộp xác nhận đổi CSV hiện bản cũ và NV1 có quyền duyệt ngoài phân công. Điện thoại được thử bằng thay kích thước vùng hiển thị trong trình duyệt. Chưa thử thiết bị vật lý hay bộ đọc màn hình.

## KT-04 · Đối chiếu yêu cầu

Số màn hình theo [danh mục](../08-DESIGN-CHECKLIST.md). P là người được đo có tài khoản, U là người có quyền nộp, D là nhân viên được duyệt, E là người có quyền xuất, A là quản trị. Các mục U, D, E luôn giới hạn theo phân công. A thao tác trong nghiên cứu được quản lý. Số KT ở cột cuối là ca sẽ chạy trên ứng dụng thật.

| FR | UC · Màn hình | Quyền · API chính | Bảng chính | Kết quả và xử lý lỗi | KT |
| --- | --- | --- | --- | --- | --- |
| 01 | 01, 13 · 1, 11 | Mọi vai trò · auth/login, me, assignments/revoke (A) | users, auth_sessions, staff_assignments | 200, 401 đăng nhập lại, 403 dừng, 404 ẩn | 05, 07, 10, 39 |
| 02 | 02, 03 · 11 | A · participants, studies, studies/{id}/participants | participants, studies, study_participants | 201, 409 dùng hồ sơ có sẵn | 06, 08 |
| 03 | 04 · 2, 3 | P, U · sessions | sessions, session_revisions | 201, 422 sửa thời gian, 409 kiểm tra đợt | 08, 09 |
| 04 | 05 · 4 | P, U · uploads, part-urls, complete | uploads, file_objects, idempotency_records | 202, gửi lặp cùng ID, 413 đổi tệp, nối lại phần thiếu | 11–13, 15–17 |
| 05 | 05 · 4, 7 | P, U · references | file_objects, reference_observations | 201 sau READY, 415 thay ảnh | 14, 15 |
| 06 | 07 · 6 | P, U và worker · check, qc-report | processing_runs, qc_reports | 200 BLOCKED sửa cột, WARN nêu giới hạn | 18–21 |
| 07 | 08 · 7 | P, U và worker · analyze, retry, cancel | processing_runs, job_attempts, metric_results | 202, 409 chạy QC mới, FAILED thử lại có kiểm soát | 20–24 |
| 08 | 06 · 5 | P, U · metadata, select-dataset | session_revisions, datasets | 200 giữ bản cũ, 409 đọc bản mới nhất | 16, 28 |
| 09 | 09 · 5–7 | Đúng phạm vi · results, signal, label-timeline | metric_results, result_artifacts | 200 hoặc lý do chưa tính được, 409 đợi hoàn tất | 22, 23, 25 |
| 10 | 09 · 2 | Đúng phạm vi · calendar, sessions | expected_sessions, sessions, processing_runs | 200 tách trống, thiếu, đang xử lý, QC lỗi | 26 |
| 11 | 08, 11 · 7, 8 | D, A duyệt · reviews, result-selections | reviews, result_selections | 201, 409 tải lại và duyệt đúng bản | 27, 28 |
| 12 | 10 · 9 | Đúng phạm vi · analytics/daily, compare | result_selections, metric_results | 200 tách nhóm, 422 chọn lại phương pháp | 29 |
| 13 | 12 · 10 | P, E · exports, files/download | export_requests, export_run_inputs, file_objects | 202, 403/404 dừng toàn bộ | 30, 31 |
| 14 | 13 · 5, 11 | A xem toàn bộ · audit-logs | audit_logs, job_attempts | 200 lọc theo ID, ngoài quyền trả 403 | 10, 24, 32 |
| 15 | 14 · 11 | A · analysis-profiles, publish | analysis_profiles, study_analysis_policies | 200 khóa bản công bố, 422 sửa cấu hình nháp | 33 |
| 16 | 03 · 2, 11 | A ghi, đọc theo phạm vi · schedule | expected_sessions, study_participants | 200, 409 tải lại lịch, chưa đặt lịch khác thiếu | 09, 26 |
| 17 | 15 · 5, 11 | A · quarantine | sessions, processing_runs, export_run_inputs, audit_logs | 200 cách ly, 404 khi truy cập lại ngoài quyền | 32 |

## Bằng chứng có thể chạy lại

Từ gốc dự án, dùng Python với PyYAML, jsonschema và openapi-spec-validator 0.9.0. Chạy `python tools/check_phase2.py` để kiểm tra OpenAPI 3.1, so đường dẫn với bảng REST, so bảng SQL với ERD và kiểm tra ví dụ JSON. Chạy `node --check prototype/app.js` và `node --check prototype/workflow.js` để kiểm tra cú pháp.

```text
Sleep: 4 rows, RMS 3 and sqrt(8), stage counts 1/1/2, missing ch2 fixture OK
68 operations, 57 paths, 26 tables
12 examples valid, 4 invalid inputs rejected
```

[Ví dụ](examples.json) gồm tạo phiên 201, complete và replay 202 cùng ID, mất quyền 404, thiếu quyền duyệt 403, xung đột khóa và QC cũ 409, giờ sai 422, QC chặn và cảnh báo, kết quả một phần và tạo báo cáo xem trước. Các trường hợp sai bị loại ở mức schema gồm mạo danh người nộp, quá 1 GiB một byte, dùng 0 cho điểm chưa tính được và chọn đồng thời xem trước với lịch sử. Kiểm tra ví dụ tĩnh không chứng minh máy chủ thực thi đúng.

Trên **cơ sở dữ liệu PostgreSQL thử trống**, chạy `psql -X -v ON_ERROR_STOP=1 -d ten_csdl_thu -f docs/phase-2/schema.sql -f docs/phase-2/check.sql`. DDL tạo bảng, ca thử tự rollback dữ liệu. Lượt kiểm tra dùng PostgreSQL 18 tạm trên máy, đã tắt sau khi chạy. Đã tạo đúng 26 bảng, ghi được phiên, liên kết CSV trùng, lượt QC và phân tích. Cả 8 lệnh sai bị từ chối đúng nhóm lỗi.

| Ràng buộc đã thử | Kết quả |
| --- | --- |
| Phân công trùng, hash chuẩn trùng trong một phiên | unique_violation |
| Revision, CSV hoặc kết quả khác phiên, dùng phương pháp chưa công bố | foreign_key_violation |
| Sửa phương pháp đã công bố, gán 0 cho chỉ số chưa tính | check_violation |

**Kết luận kỹ thuật.** KT-03 đã đi qua các luồng chính trên bản mẫu. KT-04 đã đối chiếu 17 FR, 15 UC, 11 nhóm màn hình và các ví dụ. Cần nhóm xác nhận giao diện, quyền, mẫu xuất, cách gán ngày qua đêm và các giới hạn đề xuất. Giữ KT-02 mở đến khi có xác nhận nghiệp vụ. KT-05 đến KT-40 thuộc các Phase sau. Không dùng bản mẫu để thu nhận dữ liệu thực.
