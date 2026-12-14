# Website thu thập và phân tích dữ liệu thử nghiệm

Website hỗ trợ người tham gia tự nộp dữ liệu Focus/Sleep hằng ngày và nhân viên nộp thay. Hệ thống dự kiến kiểm tra chất lượng, phân tích nền, hiển thị kết quả từng phiên và so sánh giữa các ngày.

Kế hoạch ngày 14/12/2026 gồm [7 Phase triển khai](docs/07-IMPLEMENTATION-PLAN.md), [10 hạng mục thiết kế bắt buộc](docs/08-DESIGN-CHECKLIST.md) và [40 ca kiểm thử dự kiến](docs/09-TEST-PLAN.md).

Xem [bộ thiết kế hệ thống](docs/README.md), [SRS](docs/01-SRS.md) và [khảo sát dữ liệu mẫu](docs/00-SAMPLE-DATA.md).

## Dùng thử Phase 2

Xem [phân tích dữ liệu UTT, SART và các phiếu trước – sau](docs/11-UTT-SURVEYS.md). Trong [bản mẫu](prototype/index.html), dùng tài khoản P01 và chọn **Khảo sát** trên trang Tổng quan. Phiếu trước có thể dùng cho cả Focus và Sleep nếu thời điểm phù hợp. Phiếu sau gắn riêng từng phiên.

Mở [bản mẫu PulseLab](prototype/index.html) trên trình duyệt. Chọn **Tạo phiên đo → Tiếp tục chọn tệp → Dùng mẫu lỗi → Nộp và kiểm tra**, sau đó nộp bản thay thế. Bấm tên tài khoản để chuyển giữa P01, NV1 nộp thay, NV2 duyệt và quản trị viên. Dữ liệu giả lập chỉ nằm trong bộ nhớ và được đặt lại khi tải lại trang.

Xem [thiết kế Phase 2](docs/10-PHASE-2.md), [hợp đồng OpenAPI](docs/phase-2/openapi.yaml), [DDL PostgreSQL](docs/phase-2/schema.sql) và [biên bản KT-03, KT-04](docs/phase-2/verification.md). Bản mẫu chưa kết nối API, kho tệp hay tiến trình phân tích thật. Các điểm Focus/Sleep vẫn chờ phương pháp được xác nhận.

Kiểm tra nhanh công cụ khảo sát bằng `python tools/profile_trial_csv.py --self-test`. Cách đọc dữ liệu mẫu và vị trí bằng chứng được mô tả trong [khảo sát dữ liệu](docs/00-SAMPLE-DATA.md).
