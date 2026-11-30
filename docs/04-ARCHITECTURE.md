# Kiến trúc hệ thống InternInsight

## 1. Phương án triển khai

Dùng modular monolith: một Spring Boot REST API chia module theo nghiệp vụ, một React SPA, một PostgreSQL và một MinIO private. Công nghệ dựa trên hướng đề xuất trong tài liệu đầu vào; phiên bản thư viện sẽ được chốt khi khởi tạo dự án, chưa quy định phiên bản trong thiết kế này.

```mermaid
flowchart TB
  U[Trình duyệt theo vai trò] -->|HTTPS| P[Reverse proxy cùng origin]
  P --> F[React và Vite]
  P -->|/api| B[Spring Boot REST API]
  B --> AU[Identity và access]
  B --> IM[Quản lý thực tập]
  B --> EV[Đánh giá và kết quả]
  B --> AN[Analytics và reporting]
  AU --> DB[(PostgreSQL)]
  IM --> DB
  EV --> DB
  AN --> DB
  IM --> FS[Quản lý tệp và kiểm tra upload]
  FS --> AV[Bộ quét tệp]
  FS --> M[(MinIO private)]
```

Tệp được upload/download qua API để kiểm tra quyền và giới hạn dung lượng; không đưa MinIO ra internet. Bộ quét tệp là thành phần triển khai trước khi dùng dữ liệu thật; môi trường phát triển dùng tệp mẫu, không tự đánh dấu READY khi quét thất bại.

## 2. Module backend

| Module | Trách nhiệm | Phụ thuộc nghiệp vụ |
| --- | --- | --- |
| identity | Tài khoản, phiên, đổi mật khẩu, RBAC | Không phụ thuộc nghiệp vụ thực tập |
| catalog | Khoa/ngành/lớp, hồ sơ, doanh nghiệp | identity |
| internship | Đợt, danh sách tham gia, đăng ký, phân công, kế hoạch | catalog, identity |
| activity | Nhật ký, nhiệm vụ, phản hồi | internship |
| evaluation | Template, policy, điểm, xét và công bố, đính chính | internship, activity |
| reporting | Báo cáo cá nhân, dashboard, cảnh báo, xuất tệp | internship, activity, evaluation |
| files | Upload, kiểm tra/quét, quyền tải, dọn tệp rác | Access policy của đối tượng cha |
| notification và audit | Thông báo trong hệ thống, truy vết | User và sự kiện nghiệp vụ |

Trong mỗi module: controller nhận DTO và kiểm tra hình thức; service kiểm tra quyền/quy tắc/giao dịch; repository truy vấn; entity không trả trực tiếp qua API. Chỉ tạo interface khi có nhu cầu thay thế thực tế. Không tạo microservice, message broker, Redis hoặc kho dữ liệu riêng trong bản đầu.

## 3. Xác thực và phân quyền

1. Đăng nhập trả access JWT hạn đề xuất 15 phút, giữ trong bộ nhớ frontend. Refresh token ngẫu nhiên hạn đề xuất 7 ngày trong cookie HttpOnly, Secure, SameSite=Lax, Path giới hạn cho auth.
2. Chỉ lưu hash refresh token ở DB. Refresh quay vòng token trong giao dịch; token bị dùng lại thu hồi chuỗi phiên liên quan. Thao tác refresh/logout kiểm tra Origin và CSRF token.
3. API nghiệp vụ nhận Bearer JWT. Mỗi request kiểm tra user active và `token_version` hiện tại; đổi mật khẩu/reset/khóa tài khoản tăng token_version và thu hồi refresh session để access token cũ mất hiệu lực ngay.
4. Không đưa JWT vào URL, log hoặc localStorage. Cùng origin qua reverse proxy; môi trường dev chỉ cho phép origin được cấu hình rõ.
5. Quyền theo hồ sơ được áp dụng trong service và truy vấn danh sách: STUDENT qua participant.student.user_id; LECTURER qua lecturer.user_id; COMPANY qua supervisor.user_id; ADMIN theo quyền quản trị.
6. Tệp, export, dashboard và notification link áp dụng cùng policy. `created_by` không tự cấp quyền vĩnh viễn khi người hướng dẫn đã bị thay.
7. Trả 404 cho đối tượng nằm ngoài phạm vi để không tiết lộ tồn tại; trả 403 cho hành động bị cấm trên đối tượng đã được phép xem.

Admin cấp mật khẩu tạm, buộc đổi ở lần đăng nhập đầu; không gửi mật khẩu qua thông báo trong hệ thống. Chức năng quên mật khẩu qua email nằm ngoài bản đầu, admin thực hiện reset có audit và buộc đổi.

## 4. Xử lý tệp

- Kiểm tra quyền upload hồ sơ → giới hạn stream 10 MiB → kiểm tra đuôi, MIME và chữ ký tệp → sinh object key ngẫu nhiên → lưu QUARANTINED → quét → READY hoặc REJECTED.
- MIME cho phép: application/pdf, image/jpeg, image/png. Không hỗ trợ HTML/SVG/Office/macro trong bản đầu. Tên gốc chỉ là metadata, không dùng làm đường dẫn object.
- Chỉ READY mới gắn/gửi được. Download dùng Content-Disposition attachment và nosniff; tệp PDF có thể mở qua viewer được kiểm soát sau này.
- DB và object store không có transaction chung: upload chưa liên kết có hạn 24 giờ, tác vụ dọn kiểm tra DB trước khi xóa; log lỗi và thử lại khi xóa thất bại.
- Không xóa tệp đã thuộc bản công bố/lịch sử. Chỉ chủ upload xóa tệp chưa gửi/chưa được tham chiếu; xóa không được làm mất minh chứng đã xác nhận.

## 5. Analytics và báo cáo

SQL aggregation tính KPI và series theo bộ lọc, service áp dụng định nghĩa trong SRS. Không lấy toàn bộ nhật ký về frontend để tính. Truy vấn lấy điểm hiện hành qua result_version mới nhất và tránh nhân bản hàng khi join nhiệm vụ/nhật ký/đánh giá bằng cách aggregate từng tập trước.

Dashboard trả `asOf`, filter đã áp dụng, tổng mẫu và dữ liệu trống rõ ràng. Báo cáo tổng hợp chạy trong transaction read-only REPEATABLE READ để các sheet/chỉ số cùng một snapshot. Dữ liệu lớn hơn giới hạn yêu cầu thu hẹp bộ lọc ở phiên bản đầu; thêm job bất đồng bộ khi có nhu cầu đo được.

CSV dùng UTF-8 BOM cho Excel; escape delimiter/quote/newline và vô hiệu hóa giá trị bắt đầu bằng `=`, `+`, `-`, `@`, tab/CR để ngăn công thức ngoài ý muốn. Excel dùng cell text cho đầu vào người dùng. PDF dùng template server, font tiếng Việt được đóng gói, không tải URL/HTML tùy ý từ dữ liệu người dùng.

Đề xuất Apache POI cho XLSX, JasperReports cho PDF; chọn phiên bản và kiểm tra tương thích/giấy phép khi triển khai. Chưa cần Pandas cho tổng hợp mô tả. Nếu nghiên cứu ML về sau, dùng dữ liệu đã khử định danh, có nhãn, đo chất lượng và đánh giá riêng trước khi tích hợp.

## 6. Đồng thời và tác vụ nền

- Duyệt hồ sơ, điểm và công bố chạy trong transaction với khóa/version như thiết kế DB.
- Thông báo nghiệp vụ lưu cùng transaction bằng INSERT; UI lấy lại qua API. Không cần gửi email hay broker.
- Cảnh báo tính khi truy vấn dashboard để không bị lỗi thời. Job nhắc định kỳ chỉ thêm khi có yêu cầu, cần khóa chống gửi trùng khi chạy nhiều instance.
- Job hiện có: dọn upload chưa liên kết và phiên hết hạn. Tác vụ có tính lặp an toàn và log số lượng/thất bại; không tự đổi đợt CLOSED.

## 7. Frontend và cấu trúc đề xuất

```text
backend/
  src/main/java/.../
    identity/ catalog/ internship/ activity/
    evaluation/ reporting/ files/ notification/ audit/
frontend/
  src/
    app/                 # router, session, layout
    features/            # theo nhóm nghiệp vụ
    shared/              # API client, form, table thật sự dùng chung
docs/
deploy/
```

Frontend: React + Vite + Tailwind, biểu đồ dùng Recharts theo hướng ban đầu. Server là nguồn quyết định quyền, trạng thái và điểm; ẩn nút trên UI chỉ để hướng dẫn thao tác. Chỉ lưu token trong bộ nhớ, dùng refresh để khôi phục phiên khi tải lại trang.

Trang chung: đăng nhập, đổi mật khẩu, hồ sơ, thông báo. Admin: dashboard, danh mục, tài khoản, đợt, hồ sơ chờ duyệt, kết quả. SV: hồ sơ/kế hoạch, nhật ký, nhiệm vụ, báo cáo, kết quả. GV: SV phụ trách, kế hoạch/báo cáo chờ duyệt, nhiệm vụ, đánh giá, xét kết quả. DN: hồ sơ tiếp nhận, SV được giao, nhật ký chờ xác nhận, nhiệm vụ và đánh giá.

## 8. Triển khai và kiểm thử

Docker Compose cho môi trường demo gồm proxy/frontend, backend, PostgreSQL, MinIO và bộ quét tệp. Secret nằm ngoài Git; không có tài khoản admin/mật khẩu mặc định đưa lên môi trường thật. Dùng Flyway cho schema migration, dữ liệu demo tách khỏi dữ liệu vận hành.

Log có request ID, thời gian, status và actor ID phù hợp; không ghi token, mật khẩu, nội dung nhật ký hoặc body upload. Health check phân biệt API sống và phụ thuộc sẵn sàng. Backup DB và object store nhất quán theo mốc sao lưu, mã hóa bản sao, giới hạn người tải và diễn tập phục hồi.

Khi triển khai cần: unit test công thức điểm/cảnh báo; integration test PostgreSQL cho unique/transaction/trạng thái; kiểm thử quyền theo ma trận, ID tài nguyên người khác; test hai yêu cầu duyệt/công bố đồng thời; E2E cho quy trình đủ bốn vai trò; kiểm tra PDF tiếng Việt, export và upload; đo tải theo NFR. Tài liệu hiện chưa bao gồm mã nguồn hay kết quả đo thực tế.
