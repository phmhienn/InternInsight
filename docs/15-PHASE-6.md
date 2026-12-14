# PulseLab 0.6.0 · Duyệt, so sánh và xuất báo cáo

> Tài liệu lưu theo phiên bản cũ. Từ [Phase 7](16-PHASE-7.md), website chỉ có Người tham gia và Quản trị viên. Quản trị viên đảm nhiệm việc nộp thay, duyệt và xuất báo cáo.

Ngày 15/12/2026 · [Mở website trên máy](http://127.0.0.1:8713/) · [Kiểm tra dữ liệu và đọc kết quả](14-PHASE-5.md)

## Thử một lượt từ nộp CSV đến tải PDF

Tài khoản cục bộ nằm trong `.local/docker/accounts.txt`. Trên cơ sở dữ liệu mẫu, chọn nghiên cứu **Thử nghiệm âm thanh** và P01. Chọn đúng ngày bắt đầu đo, kể cả khi Sleep kết thúc vào sáng hôm sau.

1. Đăng nhập bằng `p01` để tự nộp hoặc `nv1` để nộp thay. Vào **Lịch đo**, tạo phiên Focus hoặc Sleep, nộp CSV và chờ kiểm tra. Nếu gặp cảnh báo, mở **Xem kết quả** và đọc lý do. Tệp bị chặn cần được sửa trước khi phân tích.
2. Đăng nhập bằng `nv2`. Trong **Tổng quan**, chọn khoảng ngày bao gồm phiên vừa đo. Bấm vào ngày, đối chiếu mã phiên nếu có nhiều lần đo, rồi chọn **Xem kết quả**. Kiểm tra cấu hình, phiên bản CSV, thông tin phiên và số liệu.
3. Chọn **Chấp nhận**, ghi lý do và xác nhận. Sau đó chọn **Chọn làm kết quả chính thức** và ghi lý do lựa chọn. Nếu có người khác vừa cập nhật, tải lại để kiểm tra trước khi quyết định.
4. Trở lại **Tổng quan**. Đánh dấu các phiên cần xuất, chọn PDF, Excel hoặc CSV rồi bấm **Xuất báo cáo**. Theo dõi tại **Tệp đã yêu cầu**. Khi trạng thái chuyển sang **Sẵn sàng**, bấm **Tải**.
5. Để lấy bản cũ, mở phiên, chọn đúng phiên bản đầu vào và cấu hình, mở **Xuất riêng kết quả này**, chọn mốc **Lịch sử**. Chỉ những lần đã được chọn chính thức mới có mốc lịch sử.

Người tham gia được xem và xuất dữ liệu của mình. Nhân viên chỉ được nộp, duyệt hoặc xuất theo quyền của từng người được phân công. Quyền duyệt và xuất độc lập. Quản trị viên có thể cấu hình phân tích, xem nhật ký và cách ly phiên gán sai.

## Đọc trang Tổng quan

- Khoảng mặc định gồm 7 ngày kết thúc vào ngày đang xem trên lịch. Có thể chọn một ngày, 7 ngày, 30 ngày, cả tháng hoặc khoảng bất kỳ tối đa 366 ngày. Trang nhớ bộ lọc theo tài khoản và nghiên cứu trong thẻ trình duyệt.
- Số phiên đã nộp dựa trên CSV đang dùng. Tiến độ theo lịch tính riêng từng người, ngày và loại phiên. Phiên nộp dư không bù cho phiên thiếu ngày khác. Lọc âm thanh sẽ ẩn phần lịch vì lịch chỉ có loại phiên và số lượng.
- Cột kiểm tra và phân tích mới nhất có thể khác với bản đang dùng để báo cáo. Biểu đồ và chỉ số trong bảng lấy từ bản chính thức. Mỗi điểm ứng với một phiên. Trạng thái trùng giờ được đánh dấu để xem lại. Hệ thống không cộng thời lượng các phiên chồng lấn.
- Mỗi biểu đồ tách riêng người, Focus/Sleep, cấu hình, phiên bản và mã thuật toán, chỉ số, đơn vị. Dấu **—** biểu thị thiếu giá trị. Số 0 vẫn được tính. Tỷ lệ mẫu hợp lệ bằng số mẫu dùng chia tổng số mẫu dùng và loại của chỉ số.
- Với mỗi người, lấy trung bình các phiên có âm thanh trừ trung bình các phiên không âm thanh. Mỗi phiên hợp lệ có trọng số bằng nhau. Chọn **Tất cả** người tham gia và để âm thanh ở **Tất cả** để xem trung bình các chênh lệch cá nhân. Chỉ người có đủ hai điều kiện mới đóng góp. Mỗi người có trọng số bằng nhau.
- Hai kết quả đặt cạnh nhau gồm tập có cả cảnh báo và tập chỉ giữ QC đạt của lần chạy chính thức. Mỗi tập tính lại số người và số phiên đủ điều kiện. Điều kiện chưa rõ được tách riêng. QC ở đây kiểm tra CSV. Quy tắc lọc chất lượng App của nghiên cứu UTT cần xác nhận riêng. Chênh lệch là thống kê mô tả, chưa đủ để kết luận hiệu quả của âm thanh.

## Khảo sát và tham chiếu

Người tham gia mở **Khảo sát và điểm từ ảnh ứng dụng** trong Tổng quan để xem phiếu đã ghép, còn thiếu hoặc cần ghép lại. Focus so sánh câu hỏi tập trung hiện tại ở hai thời điểm và hiển thị riêng tự chấm trong bài. Sleep hiển thị buồn ngủ trước buổi và chất lượng ngủ sau buổi. Hai câu hỏi Sleep đo hai khái niệm khác nhau nên không lấy hiệu.

Khi nộp ảnh, chọn loại điểm trong **Đối chiếu với phiếu cá nhân**, nhập ngày trên ảnh, giá trị và đơn vị. Điểm do người nộp nhập thủ công. Hệ thống giữ nguyên giá trị như Sleep 115 và gắn cờ cần xác minh khi vượt 100, âm, sai ngày, sai loại phiên hoặc có nhiều bản. Ảnh cũ chưa gắn loại vẫn nằm trong **Tệp và phiên bản**. Phiếu cá nhân và điểm từ ảnh không được gộp vào tệp xuất chỉ số tín hiệu. Xem [đối chiếu UTT](11-UTT-SURVEYS.md).

## Duyệt, cách ly và phiên bản

- Một phiên chỉ có một lựa chọn hiện hành. Từ chối bản đang dùng, chọn bản CSV khác hoặc sửa thông tin đo sẽ kết thúc lựa chọn cũ. Quay về CSV trước đó vẫn phải chọn lại. Lịch sử lưu người thao tác, thời điểm và lý do.
- Trong **Quản trị → Cấu hình phân tích**, tạo và sửa bản nháp, sau đó công bố để khóa cấu hình. Chọn mặc định riêng cho Focus và Sleep, bật hoặc tắt tự phân tích sau kiểm tra. Có thể kiểm tra lại một đầu vào bằng cấu hình đã công bố khác. Tác vụ đã tạo giữ cấu hình tại thời điểm tạo.
- Bản này hỗ trợ thống kê mô tả v1, tùy chọn chấp nhận UTF-8 BOM và số dòng lỗi minh họa. Chưa có công thức được xác nhận để tính điểm Focus/Sleep hoặc quy đổi mã thành thời lượng. Không diễn giải tín hiệu thô thành chẩn đoán.
- Khi phát hiện gán sai người, quản trị viên chọn **Cách ly** trong **Lịch đo**, ghi lý do và xác nhận. Phiên bị ẩn khỏi lịch, truy cập tệp và báo cáo liên quan bị chặn, tác vụ chưa xong bị hủy. Tra mã phiên và lý do trong **Nhật ký thao tác**. Bản sao đã tải về máy trước đó nằm ngoài khả năng thu hồi của website.

## Quy tắc xuất

Mỗi lần chọn tối đa 100 kết quả. Chế độ chính thức chỉ nhận kết quả đã duyệt và chọn. Xem trước có nhãn **Chưa xác nhận**. Chế độ lịch sử kiểm tra quyết định và lựa chọn tại mốc yêu cầu. Báo cáo dùng dữ liệu tại thời điểm yêu cầu. Khi quyết định hoặc đầu vào thay đổi, trang tải báo bản cũ và tên tệp tải thêm tiền tố `Luu-tru-`.

Máy chủ kiểm tra quyền trên mọi phiên khi nhận yêu cầu, khi xử lý và khi tải. Chỉ người yêu cầu còn quyền trên toàn bộ dữ liệu mới được tải. Tệp CSV và Excel có mã lần chạy, thông tin phiên bản, đơn vị, số mẫu và lý do thiếu chỉ số. PDF trình bày theo từng phiên. Tệp xuất chứa chỉ số của các lần chạy đã chọn, còn so sánh nhóm hiển thị trên website.

## Kiểm thử và vận hành

**Kết quả ngày 15/12/2026** gồm 35 bài đạt qua hai lượt. Lượt hồi quy đạt 34 bài trong 121,47 giây và bỏ qua bài tùy chọn cần tệp lớn. Khi chạy riêng với CSV Sleep ngày 29/10/2026, bài còn lại đạt trong 17,79 giây, xác nhận tải tiếp sau ba phần, đủ 438.779.187 byte và khớp SHA-256. Chrome đã thử ba vai trò, duyệt và tải PDF, so sánh nhóm, hiển thị tại 1280 px và 375 px. Còn cảnh báo thư viện về HTTPX trong Starlette TestClient.

Vite và Ruff đều đạt. Bản Docker chạy migration thành công, đăng nhập được bằng ba vai trò và tải được phông chữ PDF trên Linux. Các bài tạo báo cáo dùng kho tệp tạm và cơ sở dữ liệu kiểm thử riêng.

| Ca | Bằng chứng kiểm tra |
| --- | --- |
| KT-27 | Xung đột phiên bản, từ chối sau chọn, kiểm tra lịch sử và quyền duyệt |
| KT-28 | Đổi CSV, đổi giờ đo, từ chối QC cũ, chống tạo trùng lần phân tích |
| KT-29 | Số 0, thiếu dữ liệu, phiên trùng giờ, lọc âm thanh, tách phương pháp |
| KT-30 | Đọc lại CSV, XLSX và PDF, kiểm tra dấu tiếng Việt, chữ bắt đầu bằng dấu bằng và số liệu |
| KT-31 | Báo cáo nhiều người, thu hồi quyền trong lúc chờ và sau khi lập, thử tải theo mã tệp |
| KT-32 | Cách ly khi đang xuất, chặn ghi muộn, kiểm tra quyền đọc và nhật ký |
| KT-33 | Công bố bản mới khi tác vụ đang chạy, khóa cấu hình, kiểm tra đúng loại phiên và giữ bản chính thức |

Xem [kiểm thử API](../tests/test_phase6.py), [kiểm thử Chrome](../tests/test_browser_reporting.py) và [luồng nộp tệp](../tests/test_browser_upload.py). Kiểm thử dùng schema PostgreSQL và thư mục tạm riêng. Đặt `PULSE_BROWSER` trỏ tới Chrome để chạy các bài trình duyệt. Đặt thêm `PULSE_SAMPLE` trỏ tới tệp Sleep mẫu để thử nộp tệp lớn.

Để cập nhật Docker đã cài, chạy `docker compose up -d --build --wait`. Dịch vụ init chạy migration 006 và thoát với mã 0. Dịch vụ analysis xử lý cả phân tích và xuất báo cáo. Giữ nguyên hai volume dữ liệu và kho tệp. [Phase 7](07-IMPLEMENTATION-PLAN.md) còn kiểm thử tải, khôi phục, cài mới và nghiệm thu với người dùng.
