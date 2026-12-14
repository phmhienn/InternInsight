# KT-40 · Dùng thử PulseLab 0.7.1

**Chờ thực hiện.** Cần phản hồi của một Người tham gia và một Quản trị viên. Mỗi người tự thao tác. Người quan sát ghi những chỗ phải gợi ý hoặc thao tác hộ. Ghi theo mã người thử và che thông tin nhận diện trong ảnh.

Ngày và giờ ______ · Phiên bản ______ · Người ghi ______ · Môi trường thử riêng ______

Chuẩn bị P01, P02, một Quản trị viên, nghiên cứu UTT và [Focus](focus-demo.csv), [Sleep](../phase-2/sleep-4.csv), [tệp thiếu cột](../phase-2/sleep-missing-ch2.csv). Dùng thêm tệp giả lập lớn hơn một phần tải để thử gián đoạn. Không thử khóa tài khoản hoặc cách ly phiên trên dữ liệu đang thu.

| Mã | Người thao tác và nhiệm vụ | Điều cần đối chiếu |
| --- | --- | --- |
| P1 | Người tham gia P01 đăng nhập và điền phiếu trước trong đợt đang mở | Tự nhận ra đã lưu hay đã gửi. Nếu phiếu ngoài thời gian cho phép, ghi lại cảnh báo |
| P2 | Chọn ngày, tạo Focus, thử chọn tệp rỗng rồi nộp bản hợp lệ, điền phiếu sau | Nhận ra lỗi và cách sửa. Xác định đúng phiên gắn phiếu sau |
| P3 | Đóng trình duyệt, vào lại để tìm phiên và xem kết quả | Giải thích được trạng thái kiểm tra, số mẫu và sự khác biệt giữa 0 và chưa đủ cơ sở tính |
| A1 | Quản trị viên kiểm tra nghiên cứu và lịch, chọn P01, nộp Sleep qua đêm thay P01 cùng ngày với Focus | Người nộp là quản trị viên. Hai phiên riêng theo ngày bắt đầu |
| A2 | Nộp bản thiếu cột cho phiên thử, đọc lỗi và thay tệp. Với tệp lớn, ngắt mạng và tiếp tục | Khôi phục đúng lượt tải, giữ lịch sử bản trước |
| A3 | Duyệt, chọn kết quả, tạo thêm phiên ngày khác, so sánh hai ngày, xuất và mở báo cáo | Khớp mã người, phiên, ngày, phương pháp và trạng thái duyệt |
| A4 | Trong môi trường thử, khóa rồi mở lại tài khoản P02, cách ly phiên thử gán sai và xem nhật ký | Phiên đăng nhập cũ mất hiệu lực. Phiên cách ly biến mất khỏi lịch và báo cáo dùng chung |

Để đối chiếu KT-35, thực hiện lại P2–P3 trên điện thoại thật. Ghi mẫu máy, hệ điều hành, trình duyệt, khả năng đọc thông báo, cuộn và chọn tệp. Trên máy tính thử Tab, phím mũi tên, Enter và Escape.

## Ghi nhận tại buổi thử

Mỗi dòng ghi một nhiệm vụ. Thêm dòng khi thử lại, giữ kết quả ban đầu.

| Mã | Người thử, vai trò, thiết bị | Kết quả quan sát, nhận xét nguyên văn | Bước cần trợ giúp hoặc lỗi | Đạt, không đạt hoặc bị chặn | Người xử lý, ngày thử lại và bằng chứng |
| --- | --- | --- | --- | --- | --- |
| P1 | | | | Chưa chạy | |
| P2 | | | | Chưa chạy | |
| P3 | | | | Chưa chạy | |
| A1 | | | | Chưa chạy | |
| A2 | | | | Chưa chạy | |
| A3 | | | | Chưa chạy | |
| A4 | | | | Chưa chạy | |
| KT-35 điện thoại thật | | | | Chưa chạy | |

**Kết luận của người thử**

- Người tham gia, xác nhận và ngày ______
- Quản trị viên, xác nhận và ngày ______
- Giới hạn chấp nhận được và vấn đề phải sửa ______
- Quyết định sau đối chiếu [điều kiện phát hành](../09-TEST-PLAN.md#dieu-kien-phat-hanh) ______

Không tự đánh dấu đạt từ kết quả chạy tự động. Nếu sai người, mất dữ liệu, xuất nhầm hoặc lộ thông tin, dừng thử và ghi sự cố trước khi thử lại.
