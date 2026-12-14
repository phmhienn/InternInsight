# Thiết kế website thu thập và phân tích dữ liệu thử nghiệm

[PulseLab 0.7.1](16-PHASE-7.md) hỗ trợ hai vai trò. Người tham gia tự nộp dữ liệu và trả lời khảo sát. Quản trị viên quản lý, nộp thay, duyệt và xuất báo cáo.

Hệ thống hỗ trợ cả tự nộp và nộp thay. PulseLab đã có kiểm tra và phân tích mô tả. Các chỉ số chuyên biệt chỉ bật khi có phương pháp xác nhận.

## Kế hoạch triển khai và nghiệm thu

Kế hoạch ngày 14/12/2026 dự kiến 12 tuần cho nhóm 2 người. Tuần 8 là mốc dùng thử luồng nộp dữ liệu, kiểm tra và phân tích mô tả. Tuần 12 là mốc bàn giao dự kiến sau kiểm thử và nghiệm thu.

| Tài liệu | Cách dùng |
| --- | --- |
| [07 · Kế hoạch thực hiện](07-IMPLEMENTATION-PLAN.md) | Chia việc theo 7 Phase, xem mốc trình diễn và điều kiện hoàn thành |
| [08 · Thiết kế bắt buộc](08-DESIGN-CHECKLIST.md) | Rà soát 10 hạng mục và 11 nhóm màn hình trước khi lập trình |
| [09 · Kế hoạch kiểm thử](09-TEST-PLAN.md) | Chuẩn bị dữ liệu, thực hiện 40 ca thử và ghi nhận kết quả theo từng Phase |
| [10 · Thiết kế Phase 2](10-PHASE-2.md) | Bản lưu thiết kế cũ, xem OpenAPI, SQL, quyền, luồng xử lý và [biên bản KT-03, KT-04](phase-2/verification.md) |
| [11 · Đối chiếu UTT và khảo sát](11-UTT-SURVEYS.md) | Kết quả từ 187 đêm, quy tắc ghép phiếu, đối chiếu SART và phần cần bổ sung cho các Phase sau |

## Bộ tài liệu thiết kế

Xem [hướng dẫn bản hiện hành](16-PHASE-7.md) và [biên bản dùng thử](phase-7/NGHIEM-THU.md). Tài liệu Phase 2–6 ghi lại từng mốc cũ. Quyền hiện hành theo Phase 7. [Phase 5](14-PHASE-5.md) giải thích kiểm tra và đọc kết quả. [Phase 4](13-PHASE-4.md) hướng dẫn nộp tệp và tải tiếp. [Phase 3](12-PHASE-3.md) mô tả tài khoản, phiên đo và khảo sát.

| Tài liệu | Nội dung |
| --- | --- |
| [Khảo sát dữ liệu mẫu](00-SAMPLE-DATA.md) | Bằng chứng từ hai CSV và bốn ảnh, các điểm chưa xác định |
| [Yêu cầu và quy trình](01-SRS.md) | Phân quyền, ngày thử nghiệm, upload, trạng thái, nghiệm thu |
| [Use case và trạng thái](02-USE-CASES.md) | Tác nhân, luồng chính/ngoại lệ và điều kiện chuyển trạng thái |
| [ERD và dữ liệu](03-DATABASE.md) | Người tham gia, phiên đo, tệp, job, kết quả có phiên bản |
| [Kiến trúc và giao diện](04-ARCHITECTURE.md) | Upload tiếp tục, worker nền, lưu trữ, các màn hình |
| [REST API](05-REST-API.md) | Endpoint và hợp đồng cho toàn bộ quy trình |
| [Quy trình kiểm tra và phân tích](06-ANALYSIS.md) | QC, thời gian, nhãn, chỉ số, khả năng tái lập |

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

- Quản lý người tham gia bằng mã, phiên đo và điều kiện âm thanh.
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
| Ai được thấy kết quả người tham gia | Mặc định người tham gia xem của mình, quản trị viên xem theo nghiên cứu |
| Quy mô, thời hạn lưu và tiêu chí đạt chuyên môn | Cần đơn vị thử nghiệm xác nhận trước vận hành |

## Quy ước dùng chung

- `participant` là người được đo; `user` là người thao tác; `uploader` lấy từ tài khoản đăng nhập.
- Một ngày có nhiều session; một dataset là một bản CSV bất biến của một session.
- Một run gắn chính xác dataset, metadata revision và profile version, không tự chuyển sang input mới.
- Preview là kết quả xem trước; kết quả dùng trong báo cáo chính thức cần review ACCEPTED và được chọn cho phiên.
- Phase 2 đã có bản mẫu chạy cục bộ, DDL kiểm chứng ERD và OpenAPI. Migration triển khai, dịch vụ API và xử lý dữ liệu thật thuộc các Phase sau.
