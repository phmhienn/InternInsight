# Phase 3 · Chạy PulseLab và kiểm tra nghiệp vụ

> Tài liệu lưu theo phiên bản cũ. Từ [Phase 7](16-PHASE-7.md), website chỉ có Người tham gia và Quản trị viên. Quản trị viên đảm nhiệm việc nộp thay, duyệt và xuất báo cáo.

**Ngày 14/12/2026.** React và FastAPI phục vụ cùng địa chỉ [http://127.0.0.1:8713](http://127.0.0.1:8713/). PostgreSQL lưu dữ liệu giữa các lần tải lại. Mục tiêu của bản này là kiểm thử nội bộ bằng dữ liệu giả. Bản mẫu Phase 2 trên cổng 8712 chạy độc lập.

## Khởi động trên Docker Desktop

Mở PowerShell tại thư mục chứa [compose.yaml](../compose.yaml). Máy đã khởi tạo chỉ cần dòng thứ hai. Trên máy mới, dòng đầu cần Python 3 và không cần cài thư viện Python lên máy chủ.

```powershell
python tools/docker_setup.py
docker compose up -d --build --wait
docker compose ps -a
```

- `db` chạy PostgreSQL 17 trên mạng riêng. Volume `pulselab3_pulse-data` giữ cơ sở dữ liệu. `init` chạy migration và tạo dữ liệu thử khi chưa có người dùng. Trạng thái Exited (0) của init là bình thường. `web` chỉ mở cổng 8713 trên địa chỉ loopback.
- Tài khoản và mật khẩu ban đầu nằm trong `.local/docker/accounts.txt`. Mỗi máy tạo chuỗi riêng. Khi đổi mật khẩu, tệp này không được cập nhật. Dùng menu tài khoản góc phải để đổi mật khẩu và đăng xuất. Quản trị có thể đặt lại mật khẩu tạm cho tài khoản khác.
- Dừng bằng `docker compose stop`, chạy lại bằng `docker compose up -d --wait`. Không xóa volume nếu muốn giữ dữ liệu. Giữ riêng tệp `.env` và thư mục `.local`. Mật khẩu cơ sở dữ liệu trong `.env` phải khớp volume đã tạo. Không đưa chúng vào Git hoặc gửi kèm báo cáo.
- Xem [đặc tả trực tiếp của API](http://127.0.0.1:8713/openapi.json) cho các đường dẫn hiện hành. [OpenAPI Phase 2](phase-2/openapi.yaml) mô tả cả các giai đoạn tương lai.

## Tài khoản thử và kịch bản

| Tên đăng nhập | Phạm vi thử trong nghiên cứu UTT |
| --- | --- |
| `p01`, `p02` | Tạo, sửa, xem phiên và điền khảo sát của chính mình. |
| `nv1` | Lập phiên cho P01 hoặc P03. P03 chưa có tài khoản. Không có quyền điền phiếu cá nhân, duyệt hoặc xuất. |
| `nv2` | Xem P01, không sửa phiên. Đã ghi nhận quyền duyệt và xuất dành cho giai đoạn có kết quả. |
| `admin` | Quản trị tài khoản, nghiên cứu, ghi danh, phân công, lịch kỳ vọng, phiên đo và nhật ký. Không xem trực tiếp nội dung phiếu qua API khảo sát cá nhân. |

1. Đăng nhập `p01`. Chọn nghiên cứu đang mở, chọn ngày và **Khảo sát → Thêm phiếu trước buổi**. Với dữ liệu thử, ghi 09:35 và mức tập trung 6. Tạo Focus từ 10:00 đến 10:15 cùng ngày. Chọn **Sau Focus**, ghi thời điểm sau 10:15, ghép phiếu 09:35 và chọn mức 8. Tải lại, kiểm tra lại cặp 6 → 8.
2. Đăng nhập `nv1`. Tạo Sleep cho P01 lúc 22:00, kết thúc 06:30, chọn **Kết thúc vào hôm sau**. Chọn P03 và tạo một phiên khác. Dùng **Lịch sử** để xem ai đã tạo từng bản. Dòng “Chưa nộp tệp” có nghĩa là mới tạo thông tin phiên.
3. Đăng nhập `admin`. Chọn **Quản trị**, tạo người, ghi danh vào nghiên cứu, phân công nhân viên và đặt lịch theo người, ngày, loại. Thu hồi quyền NV1 với P01 cần lý do. NV1 mất quyền ở yêu cầu tiếp theo. Tải lại danh sách để xem phạm vi mới.
4. Đóng nghiên cứu sẽ dừng tạo phiên và sửa phiếu. Mở lại cần lý do. Đợt đối chiếu trong bộ dữ liệu thử đã đóng sẵn. Lịch mặc định của UTT dự kiến một Focus và một Sleep mỗi ngày trong 7 ngày tính từ lần khởi tạo.
5. Người tham gia có bảng hỏi nền một lần và có thể tạo nhiều phiếu trước. Phiếu sau gắn với ID phiên riêng. Cho phép dùng lại phiếu trước nếu cách giờ bắt đầu từ 0 đến 6 giờ. Thiếu giờ thì lưu chưa ghép. Khi sửa thông tin phiên hoặc phiếu trước, phiếu sau cũ hiện **Cần ghép lại**.

## Kiểm chứng

[Kiểm thử API](../tests/test_phase3.py) chạy trên schema tạm PostgreSQL 18, nạp dữ liệu giả và kết nối bằng vai trò ứng dụng. Tạo lại schema mỗi lần thử. Không chạy lệnh kiểm thử trên dữ liệu người tham gia. Đã kiểm tra hai lần áp migration trên cùng schema.

| Ca | Kết quả kiểm thử |
| --- | --- |
| KT-05 | Đạt với mật khẩu sai, bắt buộc đổi mật khẩu tạm, chặn yêu cầu thiếu CSRF, vô hiệu phiên khi đổi, khóa và đăng xuất. |
| KT-06 | Đạt với mã người trùng, ghi danh trùng, NV1 thay P03, gửi lại cùng khóa và xung đột nội dung. |
| KT-07 | Đạt với 404 ngoài phân công, 403 khi không có quyền ghi, đọc khảo sát hoặc yêu cầu duyệt. Chỉ kiểm tra cổng quyền duyệt. |
| KT-08 | Đạt với DRAFT, RUNNING, CLOSED, chặn đổi trạng thái qua PATCH và lưu lý do mở lại. |
| KT-09 | Đạt phần thông tin phiên với hai Focus cùng ngày, Sleep qua đêm, sai giờ, hai bản sửa cùng version, lịch và lịch sử. Việc chuyển tệp ngày hôm sau chưa thuộc bản này. |
| KT-10 | Đạt với yêu cầu đang đăng nhập sau thu hồi, kiểm tra nhật ký và giữ người tạo ban đầu. |
| Khảo sát | Đạt với ghép đúng 6 giờ, chặn quá 1 phút, một phiếu dùng cho hai phiên, từ chối câu trả lời mâu thuẫn, trùng phiếu sau, khác người và đánh dấu cần ghép lại. |

Đã đi thử giao diện trên một bộ dữ liệu tách riêng với P01, NV1 và quản trị. Kiểm tra HTTP trên Docker gồm đăng nhập, danh sách theo quyền, lịch, mẫu khảo sát và đăng xuất. Các bản ghi thử đo trên trình duyệt nằm trong schema tạm đã dọn.

## Chạy kiểm thử trực tiếp trên Windows

Dùng Python 3.12, Node.js có npm và PostgreSQL 18 đã cài. Có thể đặt PGBIN nếu PostgreSQL nằm ngoài đường dẫn mặc định. Từ thư mục dự án chạy như sau.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
npm --prefix web ci
npm --prefix web run build
.venv/Scripts/python.exe manage.py setup
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe manage.py stop
```

Lệnh setup dùng cụm PostgreSQL riêng tại `.local/pgdata`, cổng 59643. Dữ liệu và tài khoản `.local/accounts.txt` của bản trực tiếp khác bản Docker. Nếu muốn chạy trực tiếp, dừng bản Docker để giải phóng cổng 8713 rồi chạy `.venv/Scripts/python.exe manage.py start`. Dùng Ctrl+C để dừng ứng dụng trước khi chạy lệnh stop.

## Giới hạn

Chưa có upload CSV, ảnh, dữ liệu SART, phân tích nền, duyệt kết quả hoặc xuất báo cáo thật. Chưa nhập dữ liệu thực từ Drive. Cổng kiểm tra quyền duyệt không ghi quyết định. Phiếu theo phiên bản trong [questions.json](../web/questions.json) là bộ câu hỏi thử. Cần xác nhận câu chữ, thang đo, quyền sử dụng và chính sách lưu giữ trước khi thu thật. Chưa có mã mời khảo sát cho người chưa có tài khoản. HTTP chỉ dùng cục bộ, chưa triển khai máy chủ công khai, TLS, sao lưu hoặc đo tải.
