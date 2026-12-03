# Thiết kế website thu thập và phân tích dữ liệu thử nghiệm

Bản thiết kế 0.3 ngày 03/12/2026 cho website phục vụ thử nghiệm Focus/Sleep: người tham gia hoặc nhân viên upload dữ liệu theo ngày; hệ thống kiểm tra, phân tích nền, lưu lịch sử và cho phép đối chiếu giữa các phiên/ngày.

Hệ thống hỗ trợ cả tự upload và upload thay. Chưa có script/công thức phân tích đầu vào; quy trình QC và thống kê mô tả được thiết kế trước, các chỉ số chuyên biệt chỉ bật khi có phương pháp xác nhận. Tên sản phẩm chưa chốt.

## Bộ tài liệu hiện hành

| Tài liệu | Nội dung |
| --- | --- |
| [Khảo sát dữ liệu mẫu](00-SAMPLE-DATA.md) | Bằng chứng từ hai CSV và bốn ảnh, các điểm chưa xác định |
| [Yêu cầu và quy trình](01-SRS.md) | Phân quyền, ngày thử nghiệm, upload, trạng thái, nghiệm thu |
| [Use case và trạng thái](02-USE-CASES.md) | Tác nhân, luồng chính/ngoại lệ và điều kiện chuyển trạng thái |
| [Quy trình kiểm tra và phân tích](06-ANALYSIS.md) | QC, thời gian, nhãn, chỉ số, khả năng tái lập |
| [ERD và dữ liệu](03-DATABASE.md) | Người tham gia, phiên đo, tệp, job, kết quả có phiên bản |
| [Kiến trúc và giao diện](04-ARCHITECTURE.md) | Upload tiếp tục, worker nền, lưu trữ, các màn hình |
| [REST API](05-REST-API.md) | Endpoint và hợp đồng cho toàn bộ quy trình |

## Quy trình một ngày

```mermaid
flowchart LR
  A[Chọn người tham gia và ngày] --> B[Tạo phiên Focus hoặc Sleep]
  B --> C[Upload CSV và ảnh tham chiếu]
  C --> D[Check data tự động]
  D --> E{Dữ liệu đủ điều kiện?}
  E -->|Cần bổ sung| F[Sửa metadata hoặc upload bản mới]
  F --> D
  E -->|Đạt| G[Analyze data tự động]
  G --> H[Kết quả, biểu đồ và báo cáo]
  H --> I[Lịch sử từng ngày và so sánh]
```

Một ngày có nhiều phiên; một phiên ngủ có thể qua nửa đêm. `experimentDate` mặc định là ngày bắt đầu theo múi giờ phiên, độc lập ngày upload và ngày ứng dụng gán kết quả. Không gộp Focus và Sleep vào một điểm.

## Phạm vi bản đầu

- Quản lý người tham gia bằng mã, phân công nhân viên, phiên đo và điều kiện âm thanh.
- Upload CSV lớn có thể tiếp tục; ảnh PNG/JPG là tài liệu đối chiếu, không phải dữ liệu nhãn tự động.
- Tự kiểm tra cấu trúc, kiểu dữ liệu, trục thời gian và mức độ sẵn sàng phân tích.
- Thống kê mô tả ch1/ch2, kiểm kê mã focus/stage, biểu đồ tín hiệu và lịch dữ liệu từng ngày.
- Chỉ tính thời lượng trạng thái/điểm chuyên biệt khi có quy ước nhãn, trục thời gian và thuật toán được xác nhận, có phiên bản.
- Lưu kết quả cũ, chạy lại, review và xuất báo cáo theo quyền.

## Các quyết định chưa chốt

| Vấn đề | Cách xử lý hiện tại |
| --- | --- |
| Loại thiết bị, ý nghĩa/đơn vị ch1/ch2 và x/y/z | Giữ tên cột gốc; chưa gán là EEG, µV hay gia tốc vật lý |
| Tần số lấy mẫu và timestamp theo mẫu hay gói | QC ghi nhận, chưa tự nội suy thời gian mẫu |
| Ý nghĩa sensor, mã -1, miền giá trị focus và mapping stage | Lưu mã nguyên gốc; chưa coi -1 là lỗi/giấc ngủ hay focus=68 là nhãn |
| Công thức điểm Focus/Sleep trên ứng dụng | Chưa có; không tự tạo điểm thay thế rồi gọi là tương đương |
| Âm thanh đã phát, thời gian phát và mục tiêu thử nghiệm | Người upload nhập, ảnh chỉ hỗ trợ đối chiếu |
| Ai được thấy kết quả người tham gia | Mặc định người tham gia xem của mình, nhân viên chỉ người được giao |
| Quy mô, thời hạn lưu và tiêu chí đạt chuyên môn | Cần đơn vị thử nghiệm xác nhận trước vận hành |

## Thứ tự triển khai

1. Tài khoản, người tham gia, phân công, phiên theo ngày và upload có tiếp tục.
2. QC nền, lưu tệp gốc, kết quả mô tả và biểu đồ phục vụ kiểm tra.
3. Chốt tài liệu thiết bị, mapping nhãn và thuật toán; bổ sung kết quả Focus/Sleep đủ điều kiện.
4. Review, so sánh nhiều ngày, xuất báo cáo và kiểm thử trên bộ dữ liệu chuẩn được xác nhận.

## Quy ước dùng chung

- `participant` là người được đo; `user` là người thao tác; `uploader` lấy từ tài khoản đăng nhập.
- Một ngày có nhiều session; một dataset là một bản CSV bất biến của một session.
- Một run gắn chính xác dataset, metadata revision và profile version, không tự chuyển sang input mới.
- Preview là kết quả xem trước; kết quả dùng trong báo cáo chính thức cần review ACCEPTED và được chọn cho phiên.
- Toàn bộ tài liệu trong thư mục này cùng mô tả một hệ thống. ERD là mô hình logic, API là hợp đồng thiết kế; chưa có migration/OpenAPI đầy đủ hay website vận hành.
