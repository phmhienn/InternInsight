# Phase 4 · Nộp tệp theo phiên đo

> Tài liệu lưu theo phiên bản cũ. Từ [Phase 7](16-PHASE-7.md), website chỉ có Người tham gia và Quản trị viên. Quản trị viên đảm nhiệm việc nộp thay, duyệt và xuất báo cáo.

Bản thử cục bộ ngày 14/12/2026. [Mở PulseLab](http://127.0.0.1:8713/) sau khi Docker Desktop khởi động. Từ thư mục gốc, chạy các lệnh sau nếu ứng dụng đang tắt.

```powershell
python tools/docker_setup.py
docker compose up -d --build --wait
docker compose ps -a
```

Dùng tài khoản ở `.local/docker/accounts.txt`. Lệnh khởi tạo giữ nguyên cấu hình đã có. Dịch vụ `init` kết thúc với mã 0 sau khi nâng cấp cơ sở dữ liệu. Các dịch vụ `db`, `web` và `verifier` cần tiếp tục chạy. Có thể dừng bằng `docker compose stop`. Giữ nguyên hai volume `pulse-data` và `pulse-files` và sao lưu cùng thời điểm. Lệnh `docker compose down -v` sẽ xóa dữ liệu.

## Thử trên giao diện

1. Dùng `p01` để tự nộp hoặc `nv1` để nộp thay P01 và P03. P03 chưa có tài khoản. Kiểm tra mã người đo, ngày và múi giờ trước khi xác nhận. Chỉ dùng dữ liệu thử được phép lưu trên máy.
2. Trong **Lịch đo**, chọn ngày bắt đầu, tạo hoặc mở phiên Focus hoặc Sleep. Nếu đo qua đêm, chọn **Kết thúc vào hôm sau**. Phiên bắt đầu tối 29/10 vẫn nằm ở ngày 29/10 khi nộp vào ngày khác.
3. Nhấn **Nộp tệp**, chọn hoặc thả một CSV, xác nhận người và ngày. Có thể dùng [CSV Sleep nhỏ](phase-2/sleep-4.csv). Trình duyệt đọc theo từng khối để tính SHA-256 trước khi gửi. Tiến độ băm, tải và xác minh là các bước riêng.
4. Chọn **Tạm dừng** khi đang truyền hoặc đóng trang. Để tiếp tục, đăng nhập đúng tài khoản đã bắt đầu, vào đúng phiên, chọn **Chọn lại để tiếp tục** và chọn lại tệp trên máy. Nếu tên, dung lượng hoặc SHA-256 khác, kiểm tra lại bản gốc. Chọn **Hủy lượt tải** khi muốn bỏ lượt dở. Lượt chưa hoàn tất hết hạn sau 24 giờ kể từ lúc tạo hoặc nhận phần gần nhất.
5. Trong **Tệp và phiên bản**, kiểm tra người nộp, giờ nộp, dung lượng và SHA-256. Bản CSV hợp lệ đầu tiên được chọn tự động. Bản mới giữ nguyên bản cũ. Muốn đổi, chọn **Chọn bản này**, ghi lý do rồi xác nhận. Bản trùng trong một phiên trỏ về bản gốc. Nhân viên cần quyền xuất để tải tệp về máy.
6. Nộp từng ảnh PNG hoặc JPEG, kiểm tra ngày trên ảnh, ghi nguồn và số liệu nếu có. Ngày gợi ý theo tên tệp có thể sửa. Hệ thống lưu giá trị khai báo riêng, không tự đọc số trên ảnh. Phiên chỉ có ảnh vẫn thiếu CSV.

**Đã nộp CSV** nghĩa là máy chủ đã xác minh tệp và ghi nhận phiên bản. **Chờ kiểm tra** nghĩa là đã tạo yêu cầu QC. Phase 5 sẽ xử lý cấu trúc cột, giá trị, thời gian và thống kê. Chưa có phân tích tín hiệu hoặc kết luận chuyên môn.

## Cách vận hành

- Docker giữ nguyên tên dự án `pulselab3` để dùng lại PostgreSQL của Phase 3. Migration `003_uploads.sql` bổ sung trạng thái tác vụ. Bản chạy trực tiếp qua `manage.py start` cũng khởi động tiến trình xác minh và lưu tệp tại `.local/objects` riêng với Docker.
- Kho cục bộ dùng volume riêng. API cùng nguồn nhận các phần 16 MiB qua URL ký cho đúng phiên đăng nhập, lượt tải và số phần, thời hạn tối đa 5 phút. Mỗi yêu cầu ghi cần cookie, Origin và CSRF. Máy chủ kiểm tra quyền khi cấp URL, nhận phần và hoàn tất. Chưa triển khai kho S3, TLS công khai hoặc đồng bộ Google Drive.
- Giới hạn mặc định mỗi CSV là 1 GiB, ảnh là 10 MiB và 20 triệu điểm ảnh tĩnh. Có thể giảm số byte bằng `CSV_LIMIT` và `IMAGE_LIMIT` trong `.env` rồi tạo lại dịch vụ. Mỗi tài khoản được giữ tối đa 12 lượt dở với tổng dung lượng khai báo tối đa 3 GiB. Khi ghép cần chỗ trống cho cả các phần và bản hoàn chỉnh.
- Máy chủ dùng UUID làm đường dẫn nội bộ. Tệp nằm ngoài thư mục giao diện. Quyền tải về được kiểm tra theo phiên và ghi nhật ký. Tệp gốc giữ nguyên nội dung. Chưa lọc thông tin cá nhân trong tên hoặc siêu dữ liệu ảnh.
- Trình xác minh nhận việc từ PostgreSQL. Khi bị dừng giữa chừng, trạng thái `COMPLETING` vẫn còn. Khởi động lại bằng `docker compose up -d verifier`. Xem lỗi bằng `docker compose logs --tail=30 verifier`. Nếu hết dung lượng, giải phóng chỗ trống ngoài kho hoặc tăng dung lượng Docker. Không xóa thủ công các tệp UUID. Tiến trình tự thử lại lỗi I/O và cơ sở dữ liệu sau 30 giây.
- Với cùng phiên, SHA-256, phiên bản thông tin và cấu hình phân tích, yêu cầu QC dùng chung một mã. Bản trùng vẫn giữ thông tin và tệp của lần nộp để truy vết. Tệp của hai người khác nhau được lưu độc lập.

## Hợp đồng API đang chạy

Các đường dẫn dưới đây có tiền tố `/api/v1`. Gửi khóa `Idempotency-Key` cho tạo lượt, hoàn tất, hủy, chọn bản và ghi tham chiếu. Khi thử lại một yêu cầu bị mất phản hồi, giữ nguyên nội dung và khóa.

| Thao tác | Phản hồi |
| --- | --- |
| `POST /sessions/{id}/uploads` | Tạo lượt với purpose RAW hoặc REFERENCE, tên, dung lượng, loại và SHA-256 dự kiến. RAW có schemaVersion. Ảnh có thể kèm reference. |
| `GET /sessions/{id}/uploads`, `GET /uploads/{id}` | Xem giới hạn, lượt dở hoặc lỗi gần đây của chính người nộp và các phần có trên đĩa. |
| `POST /uploads/{id}/part-urls` | Gửi partNumbers cho tối đa hai phần. PUT phần nhị phân theo URL trả về. Yêu cầu lại URL nếu hết hạn. |
| `POST /uploads/{id}/complete` | Trả 202 với trạng thái lượt tải. Khi mất phản hồi, đọc lại lượt trước khi gửi lại. |
| `POST /uploads/{id}/abort` | Ghi lý do hủy lượt đang tải. |
| `GET /sessions/{id}/datasets`, `POST /sessions/{id}/select-dataset` | Liệt kê các bản hoặc chọn bằng datasetId, version và reason. |
| `GET /files/{id}`, `GET /files/{id}/download` | Đọc thông tin hoặc tải bản đã xác minh khi đủ quyền. |
| `GET /sessions/{id}/references`, `POST /sessions/{id}/references` | Đọc và thêm ghi chú hoặc liên kết ảnh READY của cùng phiên. |

Điểm điều chỉnh so với [đặc tả dự kiến Phase 2](phase-2/openapi.yaml) là `complete` chấp nhận công việc trước. Trình duyệt đọc lại `GET /uploads/{id}` để nhận fileId và, với CSV, datasetId cùng qcRunId sau xác minh. Tệp lỗi có trạng thái FAILED và mã lỗi. Cách này tránh tạo tác vụ QC cho tệp thiếu, sai hash hay ảnh giả.

## Kiểm thử

Kết quả ngày 14/12/2026 đạt 17/17 bài tự động, gồm 7 bài hồi quy Phase 3, 9 bài API và lưu trữ Phase 4, 1 bài Chrome. Có một cảnh báo thư viện về phiên bản HTTPX dùng trong TestClient. Vite build, Ruff và Docker Compose đều qua. Trên Docker, đã kiểm tra đăng nhập ba vai trò và thử cho web ghi hai phần dữ liệu giả, verifier ghép đủ 12 byte, đối chiếu SHA-256 và dọn tệp thử. Bài thử Sleep dung lượng lớn chạy ở môi trường riêng.

Thực hiện [các bước chuẩn bị Python, PostgreSQL 18 và Node ở Phase 3](12-PHASE-3.md). Để chạy cả bài thử tùy chọn với Chrome và CSV mẫu, đặt hai biến bên dưới thành đường dẫn trên máy. Bỏ qua biến tương ứng nếu thiếu tệp mẫu hoặc trình duyệt.

```powershell
.venv/Scripts/python.exe -m pip install -r requirements.txt playwright
npm --prefix web ci
npm --prefix web run build
.venv/Scripts/python.exe manage.py setup
$env:PULSE_BROWSER = "C:/Program Files/Google/Chrome/Application/chrome.exe"
$env:PULSE_SAMPLE = "D:/sample/2026-10-29_225727_sleep_sound_raw.csv"
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe manage.py stop
```

Bộ kiểm thử dùng schema PostgreSQL riêng và thư mục tệp tạm. Mẫu Sleep chỉ đọc từ máy. Trình duyệt thử chạy trên địa chỉ loopback, tách khỏi bản Docker và tài khoản sử dụng hằng ngày.

| Ca | Đối chiếu |
| --- | --- |
| KT-09 | NV1 nộp thay P03 vào ngày sau khi bắt đầu Sleep. Lịch ghi nhận ngày bắt đầu. |
| KT-11 | Tải mẫu Sleep 438.779.187 byte. Ngắt yêu cầu phần 4 trên Chrome, tải lại trang, chọn lại tệp, gửi phần 4–27. Kiểm tra hash bản đã ghép độc lập bằng Python. |
| KT-12 | Hai yêu cầu hoàn tất đồng thời tạo một bản và một yêu cầu QC. Đổi nội dung với cùng khóa trả 409. |
| KT-13 | Từ chối thiếu phần, sai kích thước, phần đã lưu khác nội dung và SHA-256 sai. |
| KT-14 | PNG và JPEG hợp lệ được lưu. Từ chối ảnh hỏng, nội dung giả và liên kết ảnh khác phiên. |
| KT-15 | Hạ giới hạn kiểm thử để thử đúng ngưỡng và vượt 1 byte. Kiểm tra URL hết hạn, thu hồi quyền, tải về thiếu quyền. Chưa đo tải đồng thời ở mức 1 GiB. |
| KT-16 | Tệp trùng cùng phiên chỉ dùng một yêu cầu QC. Người khác có tệp riêng. Kiểm tra đổi phiên bản, xung đột cập nhật và sửa thông tin sau nộp. |
| KT-17 | Mô phỏng tiến trình dừng ngay sau ghép và trước ghi dữ liệu. Chạy lại để khôi phục, dọn lượt hủy và hết hạn, kiểm tra tệp hợp lệ còn nguyên. |

SHA-256 mẫu Sleep khớp [kết quả khảo sát](evidence/sample-profile.json) `f0d52f3097a3b259a504533f6878864d046055c3c046ba0037cea4b43c858ca1`. Kiểm thử trình duyệt còn kiểm tra tải ảnh tại chiều rộng 375 px và đọc lại sau khi đóng hộp thoại.
