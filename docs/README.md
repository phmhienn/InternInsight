# Tài liệu thiết kế dự án

## Thiết kế hiện hành từ ngày 02 tháng 12 năm 2026

Đề tài đã chuyển sang **website thu thập, kiểm tra và phân tích dữ liệu thử nghiệm theo ngày**, hỗ trợ dữ liệu Focus/Sleep và cả tự upload lẫn nhân viên upload thay.

Bắt đầu tại [bộ thiết kế dữ liệu thử nghiệm](trial-data/README.md), gồm khảo sát dữ liệu mẫu, SRS, pipeline phân tích, ERD, kiến trúc và REST API. Các tài liệu InternInsight bên dưới chỉ là lịch sử, không phải yêu cầu đang áp dụng.

## Thiết kế InternInsight trước khi đổi đề tài

Bản thiết kế 0.1 ngày 30/11/2026 dành cho website thu thập, quản lý, phân tích và báo cáo dữ liệu thực tập. Mục tiêu là đủ rõ để chia công việc, thiết kế giao diện và bắt đầu xây dựng API. Đây là thiết kế đề xuất, chưa phải quy chế được nhà trường phê duyệt.

## Tài liệu

| Tài liệu | Nội dung |
| --- | --- |
| [Đặc tả yêu cầu](01-SRS.md) | Phạm vi, phân quyền, quy tắc nghiệp vụ, tiêu chí nghiệm thu |
| [Use case và quy trình](02-USE-CASES.md) | Tác nhân, ca sử dụng, luồng nghiệp vụ và trạng thái |
| [Cơ sở dữ liệu](03-DATABASE.md) | ERD, bảng, khóa, ràng buộc và lưu lịch sử |
| [Kiến trúc](04-ARCHITECTURE.md) | Module, bảo mật, lưu tệp, phân tích, triển khai |
| [Danh sách REST API](05-REST-API.md) | Endpoint, quyền, hợp đồng dữ liệu và mã lỗi |

## Phạm vi đã dùng để thiết kế

Nền tảng phục vụ một trường, kết nối quản trị viên, sinh viên, giảng viên và người hướng dẫn doanh nghiệp. Nhà trường sở hữu các đợt thực tập và chịu trách nhiệm công bố kết quả. Dữ liệu nhiều học kỳ được lưu để so sánh.

Ưu tiên hoàn thiện nghiệp vụ và phân tích mô tả. AI/ML, chat thời gian thực, tích hợp hệ thống đào tạo và đăng ký tuyển dụng công khai nằm ngoài phiên bản đầu. Chưa cần dịch vụ Python riêng; KPI được tính từ PostgreSQL qua Spring Boot.

## Các giả định cần xác nhận trước khi khóa thiết kế

| Vấn đề | Mặc định trong bản này | Ảnh hưởng khi thay đổi |
| --- | --- | --- |
| Đơn vị vận hành | Một trường, nhiều khoa/ngành/lớp | Nhiều trường cần mô hình tenant và cách ly dữ liệu |
| Đăng ký | Một hồ sơ cho mỗi sinh viên trong một đợt | Nhiều nơi thực tập cần tách hồ sơ và các lần bố trí |
| Trùng thời gian | Không có hai hồ sơ đã duyệt trùng lịch | Ngoại lệ cần quyền phê duyệt và ghi lý do |
| Tài khoản | Admin cấp, không tự đăng ký công khai | Mở đăng ký cần xác thực và kiểm duyệt |
| Nhật ký | Một bản/ngày, doanh nghiệp xác nhận | Nhật ký tuần hoặc duyệt hai cấp cần điều chỉnh |
| Điểm | Thang 10, doanh nghiệp 40%, giảng viên 60% | Phải xác nhận với quy chế trường |
| Hoàn thành | Đủ giờ, đủ nhật ký, đủ nhiệm vụ, báo cáo duyệt, điểm đạt | Điều kiện chính thức cần trường quyết định |
| Đính kèm | PDF/JPG/PNG, tối đa 10 MiB/tệp | Định dạng và dung lượng có thể cấu hình |
| Quy mô kiểm thử | 2.000 sinh viên/đợt, 100 người dùng đồng thời | Cần đo và điều chỉnh theo hạ tầng thật |
| Nhân sự và thời hạn | Chưa xác định | Chỉ đề xuất thứ tự triển khai, chưa cam kết lịch |

Các giá trị trên là mặc định đề xuất, không suy ra từ quy định của bất kỳ trường nào. Mọi cấu hình ảnh hưởng điểm được cố định khi mở đợt.

## Thứ tự triển khai

1. Xác thực, phân quyền, danh mục, tài khoản và đợt thực tập.
2. Đăng ký, doanh nghiệp xác nhận, phân công giảng viên và duyệt hồ sơ.
3. Kế hoạch, nhiệm vụ, nhật ký, minh chứng và thông báo trong hệ thống.
4. Đánh giá, báo cáo cá nhân, xét hoàn thành và công bố kết quả.
5. Dashboard, bộ lọc, cảnh báo, xuất CSV/Excel/PDF và kiểm thử xuyên suốt.

Mỗi bước cần kiểm tra quyền truy cập theo hồ sơ trước khi chuyển sang bước kế tiếp. Phiên bản đầu hoàn chỉnh bao gồm cả năm bước.
