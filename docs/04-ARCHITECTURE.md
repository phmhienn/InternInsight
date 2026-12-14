# Kiến trúc và giao diện website thử nghiệm

## 1. Công nghệ đề xuất

React + Vite cho giao diện; FastAPI cho API và Python worker dùng chung package nghiệp vụ; PostgreSQL cho metadata/job; object storage private có API multipart tương thích S3 cho tệp lớn. API và worker dùng chung một codebase Python cho kiểm tra và phân tích dữ liệu. Chưa có mã nguồn hoặc phiên bản thư viện được chốt.

```mermaid
flowchart TB
  U[Người tham gia hoặc quản trị viên] --> UI[React website]
  UI -->|HTTPS, metadata và trạng thái| API[FastAPI]
  UI -->|Upload parts bằng URL có hạn| OS[(Object storage private)]
  API --> DB[(PostgreSQL)]
  API -->|Khởi tạo, xác minh, complete multipart| OS
  W[Python worker riêng] -->|Claim job, lease, commit| DB
  W -->|Đọc raw, ghi artifacts| OS
  API -->|Đọc kết quả và dữ liệu rút gọn| OS
```

API và worker là hai process từ cùng codebase, không phải hai nhóm nghiệp vụ microservice. Không xử lý CSV hàng trăm MB trong HTTP request hoặc task chỉ gắn vòng đời API. Tài liệu FastAPI phân biệt tác vụ nền nhỏ với xử lý nặng cần cơ chế chạy riêng: [Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/).

## 2. Upload tiếp tục khi mất mạng

1. API xác thực quyền session, dung lượng và quota; tạo object key ngẫu nhiên, upload record và storage multipart ID.
2. Đề xuất part 16 MiB, tối đa hai part đồng thời để hạn chế RAM trình duyệt. API cấp URL ngắn hạn cho đúng object/upload/part, không cấp credentials bucket.
3. Trình duyệt upload part trực tiếp; CORS giới hạn origin/header cần thiết. Upload progress hiển thị byte, độc lập progress xử lý.
4. Resume gọi API đối chiếu ListParts phía storage, kiểm tra đúng user/session/quyền còn hiệu lực; URL hết hạn được cấp lại. Không mặc định một file cùng tên là file cũ, cần so size và fingerprint/checksum của file đã chọn.
5. Complete chỉ do API thực hiện sau kiểm tra số phần, thứ tự, kích thước từng phần và tổng mong đợi; ghi trạng thái COMPLETING, hoàn tất object, tạo dataset VERIFYING và enqueue QC.
6. Worker tính SHA-256 toàn object theo stream và so expected hash nếu có. ETag multipart không được coi là SHA-256 toàn tệp.
7. Job dọn abort upload quá 24 giờ không hoạt động và xóa object mồ côi sau kiểm tra DB; giới hạn quota cả multipart chưa complete. Reconcile trạng thái nếu process chết giữa storage complete và DB commit.

S3 multipart cho phép upload từng phần và gửi lại phần lỗi; complete mới ghép object. Cách triển khai dựa trên [tài liệu multipart của S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html), cần kiểm thử tương thích cụ thể với storage được chọn. Không suy rằng mọi tính năng checksum của AWS đều có trên MinIO.

URL upload có hạn đề xuất 5 phút; thu hồi quyền ngăn cấp URL mới nhưng URL đã cấp còn hiệu lực đến khi hết hạn. Complete vẫn kiểm tra lại quyền. Đường download nhạy cảm đi qua API stream để kiểm tra quyền tại thời điểm tải, không có public bucket.

## 3. Queue và độ bền job

Bản đầu dùng bảng processing_runs trong PostgreSQL, worker claim bằng `FOR UPDATE SKIP LOCKED`, ghi lease và commit ngay. PostgreSQL mô tả SKIP LOCKED phù hợp với các consumer trên bảng dạng queue trong [tài liệu SELECT](https://www.postgresql.org/docs/current/sql-select.html). Đây không phải cách lấy snapshot phân tích nhất quán.

- Một worker chạy một job nặng tại một thời điểm cho demo; heartbeat định kỳ, timeout và retry tối đa đề xuất ba lần cho lỗi hạ tầng.
- Schema sai hoặc thiếu metadata không retry tự động như lỗi mạng; trả QC/metric reason để người dùng bổ sung.
- Lease hết hạn được scheduler nhỏ thu hồi. Mọi ghi kết quả có attempt token để chặn worker cũ commit muộn.
- Artifact ghi vào prefix theo run/attempt; chỉ trỏ DB tới artifacts đã hoàn tất. Attempt thất bại được dọn sau khi chắc chắn không được tham chiếu.
- Chạy lại cùng fingerprint trả run có sẵn. Run lỗi có endpoint retry riêng; không sinh vô hạn job trùng khi người dùng bấm nhiều lần.
- Thành công QC và enqueue ANALYSIS trong cùng DB transaction sau khi tệp đã toàn vẹn; không phụ thuộc trình duyệt còn mở.

Chưa cần Redis/Celery; bổ sung hàng đợi chuyên dụng khi số job, ưu tiên hoặc vận hành nhiều worker vượt khả năng đã đo của phương án DB queue.

## 4. Phân tích và hiển thị dữ liệu lớn

Worker parse theo chunk bằng thư viện dữ liệu Python được chọn khi triển khai; dùng tích lũy mean/variance/RMS và counter. Không đổi dòng timestamp trùng thành một mẫu. Tạo Parquet chuẩn hóa khi có lợi cho xem lại/feature, giữ raw riêng và version quy tắc chuyển đổi.

Trình duyệt nhận envelope min/max/mean theo bucket hoặc số điểm giới hạn, không nhận hàng triệu điểm. Endpoint signal cho tối đa 5.000 bucket mỗi kênh trong phạm vi người dùng chọn; trục sampleIndex nếu chưa có timeline đáng tin cậy. Envelope chỉ phục vụ hiển thị, không dùng để tính feature. Timeline nhãn dùng run-length/interval đã xác định; unknown/gap không bị lấp bằng đường liên tục.

Chart và API cần trả loại trục, đơn vị hoặc “chưa xác định”, downsampling method, số mẫu và runId. Report cùng runId phải khớp UI; số liệu ứng dụng tham chiếu hiển thị ở vùng riêng.

## 5. Các màn hình

| Màn hình | Nội dung và hành động chính |
| --- | --- |
| Tổng quan | Chọn nghiên cứu/người/ngày; số phiên, chờ upload, QC lỗi, đang chạy, đã review |
| Lịch dữ liệu | Ngày thử nghiệm, các phiên Focus/Sleep; biểu tượng thiếu chỉ khi có lịch yêu cầu |
| Upload | Chọn participant/ngày/loại; nhập thiết bị, giờ, audio; upload progress/resume; ảnh tùy chọn |
| Check data | Header, số dòng, QC findings theo mức/cột, giả định thời gian, yêu cầu bổ sung |
| Analyze | Giai đoạn xử lý, số dòng đã đọc hoặc progress ước lượng; không giả phần trăm chính xác |
| Kết quả phiên | Chất lượng, số mô tả, đồ thị raw rút gọn, mã/nhãn, chỉ số unavailable và lý do |
| So sánh ngày | Chọn metric/phương pháp tương thích, ngưỡng bao phủ, từng phiên hoặc phép gộp đã định nghĩa |
| Review | Dataset/revision/profile, artifacts, ACCEPTED/REJECTED và chọn kết quả chính thức |
| Quản trị | Tài khoản, ghi danh, lịch yêu cầu, schema/mapping/profile, audit và quota |

Wireframe kết quả theo ngày:

```text
Người tham gia P001  |  Ngày thử nghiệm 29/10/2026  |  Focus / Sleep
Phiên Focus: 22:01…22:11  |  Bản CSV v1  |  Kết quả run…
[Đã upload] [QC cảnh báo] [Phân tích mô tả hoàn tất] [Chưa review]

Số dòng      Khoảng đồng hồ       Nhãn/điểm
156.825      10m27,901s (*)       Chưa đủ mapping để tính

Tín hiệu ch1/ch2 theo sampleIndex  |  Phân bố mã nguyên gốc
Các vấn đề: timestamp trùng; chưa có đơn vị và quy ước nhãn
Ảnh ứng dụng tham chiếu           |  Phiên bản và giới hạn phương pháp
[Bổ sung metadata] [Upload bản mới] [Chạy lại] [Review] [Xuất báo cáo]
```

(*) Ví dụ khoảng đồng hồ trên dữ liệu mẫu; cần xác nhận ngày/múi giờ trước khi dùng như metric chính thức.

## 6. Bảo mật và vận hành

API dùng phiên server lưu hash token, cookie HttpOnly/Secure/SameSite, cùng origin qua reverse proxy; mọi request thay đổi trạng thái kiểm tra CSRF/Origin. Hash mật khẩu bằng thuật toán được framework hỗ trợ và cấu hình an toàn khi triển khai. Khóa user/đổi mật khẩu thu hồi phiên ngay. Mật khẩu tạm đặt must_change_password, chỉ cho xem /me, đổi mật khẩu và logout trước khi đổi thành công.

Kiểm tra scope ở service và truy vấn; file/download/export/run phải truy ra session → enrollment → tài khoản liên kết hoặc quyền quản trị. Export nhiều phiên kiểm tra toàn bộ input, không chỉ người tạo. Phiên quarantine bị ẩn khỏi participant ở mọi endpoint, gồm artifact/reference/export đã sinh; worker hủy hoặc không commit tác vụ liên quan. CSV là dữ liệu, không phải code; giới hạn field size, số cột, row length, thời gian xử lý, RAM và đĩa tạm. Không hỗ trợ ZIP trong bản đầu. Dọn tên tệp khi download và dùng nosniff; ảnh kiểm tra loại thật, không cho SVG/HTML.

CSV/XLSX xuất không để nội dung người dùng trở thành công thức. PDF dùng template kiểm soát và font tiếng Việt, không render URL tùy ý. Báo cáo có source hash, runId, profile version và nhãn review; log chỉ có ID kỹ thuật, không dump nội dung raw hoặc tên thật.

Docker Compose demo gồm UI/proxy, API, worker, PostgreSQL và object store. Secret ngoài Git; backup DB và object cùng mốc, hạn chế quyền tải, diễn tập restore. Dữ liệu thật chỉ dùng sau khi chốt quyền xem, lưu/xóa và việc chia sẻ kết quả với người tham gia.

## 7. Kiểm chứng khi triển khai

Benchmark cả CSV Sleep mẫu; đo RSS, thời gian đọc/QC/phân tích/downsample, số byte truyền UI. Kiểm thử resume/retry/lease, complete lặp, stale metadata, checksum sai, quyền bị thu hồi giữa upload và complete, file tham chiếu từ người khác, unknown label và qua đêm. Các kiểm thử này mới là kế hoạch; chưa có website hay worker vận hành trong bộ thiết kế hiện tại.
