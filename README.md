# PulseLab 0.7.1

Website thu thập dữ liệu Focus và Sleep theo ngày, ghi nhận khảo sát trước và sau thử nghiệm, kiểm tra CSV và phân tích từng phiên. Bản ngày 15/12/2026 có hai vai trò.

- **Người tham gia** tự nộp, điền phiếu, xem kết quả và xuất dữ liệu của mình.
- **Quản trị viên** quản lý tài khoản, nghiên cứu và lịch, nộp thay, duyệt và chọn kết quả, so sánh, xuất báo cáo và cách ly phiên sai.

## Chạy trên máy cá nhân

Cài Docker Desktop với Linux containers và Python 3.12. Mở PowerShell trong thư mục có `compose.yaml` và chạy lần lượt.

```powershell
python tools/docker_setup.py
docker compose up -d --build --wait
docker compose ps -a
```

Mở [PulseLab](http://127.0.0.1:8713/). Mật khẩu khởi tạo riêng từng máy nằm trong `.local/docker/accounts.txt`. Dùng `p01` hoặc `p02` cho Người tham gia và `admin` cho Quản trị viên. Giữ kín tệp tài khoản và `.env`. Khi nâng cấp hệ thống đã có dữ liệu, [sao lưu trước](docs/16-PHASE-7.md#backup).

## Dùng thử

Trong **Lịch đo**, chọn ngày 29/10/2026, tạo phiên Focus, nộp [CSV Focus](docs/phase-7/focus-demo.csv) và mở **Xem kết quả**. Quản trị viên chọn đúng P01, tạo phiên Sleep cùng ngày và nộp [CSV Sleep qua đêm](docs/phase-2/sleep-4.csv). Vào **Tổng quan** để đối chiếu và xuất CSV, XLSX hoặc PDF. Xem [báo cáo mẫu](docs/phase-7/report-demo.csv).

[Hướng dẫn vận hành và kết quả Phase 7](docs/16-PHASE-7.md) · [Biên bản nghiệm thu hai vai trò](docs/phase-7/NGHIEM-THU.md) · [OpenAPI](docs/phase-7/openapi.json) · [Bộ thiết kế](docs/README.md) · [Kế hoạch](docs/07-IMPLEMENTATION-PLAN.md) · [40 ca kiểm thử](docs/09-TEST-PLAN.md)

Bản này phân tích mô tả. Điểm Focus, Sleep và thời lượng theo nhãn cần phương pháp đã xác nhận. Chưa có biên bản dùng thử thực tế. Các tài liệu Phase 2–6 mô tả những phiên bản trước và được giữ để đối chiếu.
