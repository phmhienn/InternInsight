# Yêu cầu và quy trình thu thập dữ liệu thử nghiệm

## 1. Mục tiêu

Nhận dữ liệu Focus/Sleep mỗi ngày, giữ nguyên bản gốc, kiểm tra tính hợp lệ, thực hiện phân tích có thể truy vết và hiển thị kết quả theo người tham gia/ngày/phiên. Kết quả kỹ thuật và kết luận chuyên môn được phân biệt rõ, không dùng số mẫu thay cho thời lượng khi chưa có cơ sở thời gian.

## 2. Vai trò

| Quyền | Người tham gia | Nhân viên thử nghiệm | Quản trị viên |
| --- | --- | --- | --- |
| Hồ sơ cá nhân | Của mình | Tối thiểu của người được giao | Quản lý toàn bộ |
| Tạo phiên, upload | Của mình | Thay người đang được giao | Hỗ trợ theo quyền quản trị |
| Xem QC và kết quả | Của mình | Người được giao | Toàn hệ thống |
| Bổ sung metadata, bản dữ liệu mới | Của mình, tạo phiên bản mới | Người được giao, tạo phiên bản mới | Theo cùng quy tắc phiên bản |
| Xác nhận kết quả phân tích | Không | Người được giao, độc lập người upload khi nhân sự cho phép | Người có quyền REVIEW |
| Phân công và cấu hình thuật toán | Không | Không | Thực hiện, lưu phiên bản |
| Tải dữ liệu thô, export | Của mình | Người được giao có quyền EXPORT | Theo quyền được cấp, ghi audit |

Người thử nghiệm là `participant`, người thao tác là `user`; hai khái niệm không đồng nhất. Participant có thể không có tài khoản. Một nhân viên phụ trách nhiều participant. Mỗi upload lưu riêng participant, uploader và thời điểm upload; không gán dữ liệu cho uploader khi họ upload thay.

Mặc định không có đăng ký công khai. Admin cấp tài khoản và phân công. Khi thu hồi phân công, nhân viên mất quyền xem cả phiên cũ; audit vẫn giữ danh tính người thao tác. Không công khai danh sách người tham gia hay cho xem chỉ bằng ID/đường dẫn tệp.

## 3. Đối tượng nghiệp vụ

- **Nghiên cứu/đợt thử nghiệm:** định nghĩa mục tiêu, thời gian, schema và cấu hình phân tích cho phép.
- **Người tham gia:** mã nội bộ, trạng thái, tài khoản tự upload nếu có; thông tin nhận dạng tách khỏi dữ liệu phân tích.
- **Phiên đo:** một lần đo Focus hoặc Sleep; có ngày thử nghiệm, múi giờ, bắt đầu/kết thúc, thiết bị và điều kiện âm thanh.
- **Bản dữ liệu:** CSV bất biến của phiên; upload thay tạo bản mới, không ghi đè bản cũ. Bản đầu hỗ trợ một CSV thô cho mỗi bản dữ liệu; nhiều lần đo tạo nhiều phiên.
- **Lần chạy:** QC hoặc phân tích với bộ input, schema, cấu hình, thuật toán và phiên bản cụ thể.
- **Kết quả:** bảng chỉ số, biểu đồ, cảnh báo/giới hạn và artifacts của một lần chạy; kết quả hoàn tất vẫn cần phân biệt chưa review/đã xác nhận.

## 4. Yêu cầu chức năng

| ID | Chức năng | Điều kiện nghiệm thu |
| --- | --- | --- |
| FR-01 | Đăng nhập, phân quyền, phân công | Participant không đọc được của người khác; nhân viên chỉ người được giao |
| FR-02 | Quản lý người tham gia và đợt | Mã participant duy nhất toàn hệ thống, mỗi người tham gia mỗi đợt tối đa một enrollment; không đưa tên thật vào object key |
| FR-03 | Tạo phiên theo ngày | Nhiều phiên/ngày; Focus/Sleep tách loại; ghi múi giờ và ngày gán |
| FR-04 | Upload CSV lớn | Resume sau mất kết nối; tiến độ byte; không bắt upload lại phần đã nhận |
| FR-05 | Upload ảnh tham chiếu | PNG/JPG gắn phiên, mô tả nguồn/ngày ảnh; không tự suy nhãn từ ảnh |
| FR-06 | Check data tự động | Sau complete tự chạy QC; lỗi chỉ rõ cột, dòng ví dụ, số lượng và mức độ |
| FR-07 | Analyze data tự động | Chỉ chạy chỉ số có đủ điều kiện; job nền tiếp tục khi đóng trình duyệt |
| FR-08 | Bổ sung và thay dữ liệu | Giữ tệp cũ; phiên bản mới có hash và uploader riêng; kết quả cũ không bị sửa |
| FR-09 | Kết quả từng phiên | QC, chỉ số, tín hiệu rút gọn, phân bố mã/nhãn, thiếu dữ liệu và phương pháp |
| FR-10 | Lịch sử từng ngày | Phân biệt ngày chưa nộp, chỉ Focus, chỉ Sleep, đủ theo kế hoạch, lỗi QC, chờ xử lý |
| FR-11 | Review và chạy lại | Lý do review/reject; rerun có cấu hình cố định và lịch sử |
| FR-12 | So sánh nhiều ngày | Chỉ so cùng loại/chỉ số/đơn vị/thuật toán tương thích, hiển thị cỡ mẫu và phần thiếu |
| FR-13 | Báo cáo | CSV/XLSX chỉ số, PDF tổng hợp; xuất kết quả đã chọn, có phiên bản/giới hạn |
| FR-14 | Truy vết | Ai upload, ai sửa metadata, ai chạy/review, input nào và thuật toán nào |
| FR-15 | Phiên bản phương pháp | Profile PUBLISHED bất biến; cấu hình Focus/Sleep riêng; chỉ bật score nếu registry có phương pháp được xác nhận |
| FR-16 | Lịch thu thập | Số phiên kỳ vọng theo người/ngày/loại; tách tình trạng đã nộp với chất lượng/phân tích |
| FR-17 | Cách ly dữ liệu gán sai | Admin ẩn phiên khỏi người tham gia/nhân viên, hủy job chưa xong và chặn tải/xuất theo phiên |

## 5. Quy tắc ngày và phiên

1. `experimentDate` do người upload xác nhận, mặc định ngày bắt đầu theo `timezone`; `uploadedAt` do server ghi. Không dùng thời điểm upload làm ngày đo.
2. Phiên ngủ từ tối 29 đến sáng 30 mặc định thuộc ngày thử nghiệm 29, có cả startedAt/endedAt. Ảnh ứng dụng có thể ghi ngày 30; lưu `referenceDate` riêng và không tự chuyển dữ liệu sang ngày 30.
3. Không lấy ngày/tên participant từ tên thư mục làm sự thật. Tên tệp gợi ý metadata, người upload xác nhận; thời điểm trong CSV được đối chiếu lại.
4. Thay thời gian hoặc metadata ảnh hưởng phân tích tạo phiên bản metadata mới và đánh dấu kết quả trước đó không còn khớp; không sửa ngầm kết quả đã review. Study/participant/loại phiên bất biến từ khi có upload. Sai người thì admin cách ly phiên (ẩn khỏi truy cập participant/staff), tạo phiên đúng và upload lại có audit; không chuyển object bằng sửa metadata.
5. Chỉ đánh dấu “thiếu dữ liệu ngày” nếu ngày đó có lịch yêu cầu đã cấu hình. Nếu chưa có kế hoạch, hiển thị “chưa có dữ liệu”, không kết luận vi phạm.
6. “Upload thành công”, “QC đạt”, “phân tích hoàn tất” và “đã review” là các trạng thái riêng. Không gọi phân tích thành công là thử nghiệm đạt mục tiêu chuyên môn.
7. Nghiên cứu có trạng thái DRAFT/RUNNING/CLOSED: admin thiết lập rồi mở RUNNING; chỉ RUNNING cho tạo phiên, upload và bổ sung metadata. CLOSED vẫn cho đọc/xuất và nhân viên có quyền/admin chạy lại trên input đã lưu; không ghi dữ liệu mới. Admin mở lại với lý do khi cần bổ sung dữ liệu.
8. Mỗi loại Focus/Sleep có profile cơ bản PUBLISHED cho QC và thống kê mô tả. Mặc định tự chạy check→analyze khi upload xong; thiếu mapping không ngăn các thống kê đủ điều kiện. Profile được chụp tại enqueue, thay default sau đó không đổi job đang chạy.
9. Dataset đầu tiên được chọn cho phiên; bản thay thế cần chọn tường minh. Đổi dataset hoặc metadata tạo input mới và làm selection kết quả cũ stale; lịch sử vẫn đọc được. Metadata đã xác nhận không bị sửa tại chỗ.
10. Lịch ngày đếm số session không trùng có selected dataset AVAILABLE là “đã nộp”; archived/quarantined không tính. QC và review hiển thị riêng, không đánh dấu “dữ liệu đạt” chỉ vì đã đủ số phiên.
11. Sau ACCEPTED vẫn có thể REJECTED bằng quyết định review mới kèm lý do; selection cũ lập tức không còn hợp lệ cho báo cáo hiện hành. Người tham gia không tự review hay thay selection kết quả chính thức.

## 6. Trạng thái

| Đối tượng | Trạng thái |
| --- | --- |
| Upload | INITIATED → UPLOADING → COMPLETING → COMPLETED; nhánh EXPIRED/ABORTED/FAILED |
| Job QC/ANALYSIS | QUEUED → RUNNING → SUCCEEDED/FAILED/CANCELED; retry tạo attempt có lease mới |
| QC report | PASS / WARN / BLOCKED; findings theo STRUCTURE/TIME/LABEL/SIGNAL/METADATA |
| Metric | AVAILABLE / NOT_COMPUTABLE / NOT_APPLICABLE; thiếu kết quả không điền 0 |
| Review | UNREVIEWED → ACCEPTED/REJECTED; quyết định mới là bản ghi mới |
| Nghiên cứu | DRAFT → RUNNING → CLOSED; admin mở lại CLOSED → RUNNING có lý do |

QC có cờ capability theo nhóm chỉ số. WARN cho phép tự chạy nhóm đủ điều kiện. BLOCKED cấu trúc/hash không chạy phân tích; thiếu mapping nhãn chỉ chặn chỉ số nhãn, vẫn có thể phân tích số mô tả nếu cấu trúc hợp lệ. Trạng thái hiển thị phiên được suy ra từ bản dữ liệu đang chọn và các job, không lưu thêm một cột tổng dễ bị lệch.

## 7. Luồng chính và ngoại lệ

```mermaid
flowchart TD
  A[Người tham gia hoặc nhân viên đăng nhập] --> B[Chọn participant và ngày]
  B --> C[Nhập loại phiên, thời gian, thiết bị, âm thanh]
  C --> D[Upload CSV theo từng phần, đính kèm ảnh]
  D --> E[Server xác nhận đầy đủ phần và tạo QC job]
  E --> F[Worker kiểm tra hash, schema, số và thời gian]
  F --> G{Lỗi chặn?}
  G -->|Có| H[Hiển thị findings, yêu cầu bổ sung hoặc bản mới]
  G -->|Không| I[Chạy các phép phân tích đủ điều kiện]
  I --> J[Kết quả kèm phần chưa tính được]
  J --> K[Nhân viên review và xuất báo cáo]
  K --> L[So sánh với các ngày tương thích]
```

- Mất mạng: hỏi server danh sách phần đã nhận rồi tiếp tục, không dựa duy nhất localStorage.
- Worker chết: job có heartbeat/lease, được thu hồi và retry; chỉ attempt đang giữ lease mới được commit kết quả.
- CSV trùng hash cùng phiên: worker sau verify đánh dấu bản mới DUPLICATE, liên kết bản canonical đã có và tránh phân tích trùng cùng input; API trạng thái hướng về bản canonical. Hash giống giữa hai participant không tự nối hay tiết lộ dữ liệu, chỉ người có quyền trên cả hai mới rà soát được.
- Tệp/metadata sai: bản cũ vẫn giữ, tạo bản mới; không sửa trực tiếp CSV gốc.
- Chạy lại thuật toán: giữ kết quả cũ; kết quả mới không tự thay bản đã review cho báo cáo lịch sử.

## 8. Phi chức năng và kiểm thử

- Giới hạn đề xuất: 1 GiB/CSV, 10 MiB/ảnh, UTF-8/BOM và dấu phẩy cho schema mẫu; ảnh JPG/PNG. Giới hạn được cấu hình riêng cho từng loại tệp.
- Worker đọc theo chunk/stream; không nạp nguyên CSV 439 MB vào RAM hoặc trả hàng triệu dòng cho trình duyệt. Mục tiêu ban đầu dưới 1 GiB RAM/job phải được đo với dữ liệu mẫu trước cam kết.
- API metadata mục tiêu p95 < 1 giây ở 20 người dùng đồng thời; thời gian phân tích được benchmark riêng, không cam kết khi chưa chạy thuật toán thực tế.
- HTTPS, tệp private, tài khoản hash mật khẩu, giới hạn đăng nhập, audit; sao lưu metadata và objects cùng mốc, thử phục hồi.
- Không ghi tên thật/nội dung CSV vào log; export dữ liệu có quyền riêng và audit. Thời hạn lưu/xóa, phạm vi đồng ý tham gia cần được đơn vị xác nhận; chưa tự đặt chính sách xóa dữ liệu nghiên cứu.
- Nghiệm thu bắt buộc: upload resume, QC cột thiếu/sai kiểu/NaN, timestamp trùng/qua đêm/đảo chiều, version cũ, tệp trùng, job chết/retry, quyền upload thay/thu hồi quyền, kết quả thiếu không thành 0, đối chiếu chỉ số với bộ chuẩn.

## 9. Đối chiếu yêu cầu với thiết kế

| Yêu cầu | Use case | Dữ liệu/API trọng tâm |
| --- | --- | --- |
| FR-01, FR-02 | UC-01, UC-02 | users, participants, assignments; auth và quản trị |
| FR-03, FR-16 | UC-03, UC-04 | sessions, revisions, expected_sessions; calendar |
| FR-04, FR-05, FR-08 | UC-05, UC-06 | uploads, datasets, references; upload multipart |
| FR-06, FR-07, FR-15 | UC-07, UC-08, UC-14 | profiles, processing_runs, qc_reports, metric_results |
| FR-09, FR-10, FR-12 | UC-09, UC-10 | signal artifacts, calendar, analytics |
| FR-11, FR-13 | UC-11, UC-12 | reviews, selections, exports |
| FR-14, FR-17 | UC-13, UC-15 | audit_logs, quarantine và thu hồi quyền |

Các ca sử dụng trong [Use case](02-USE-CASES.md), dữ liệu trong [ERD](03-DATABASE.md), xử lý nền trong [kiến trúc](04-ARCHITECTURE.md), hợp đồng trong [REST API](05-REST-API.md) và định nghĩa phép tính trong [pipeline phân tích](06-ANALYSIS.md) áp dụng cùng quy tắc trên.
