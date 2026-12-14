# Phase 7 · Kiểm thử và bàn giao PulseLab 0.7.1

Ngày 15/12/2026 · [Mở website](http://127.0.0.1:8713/) · [OpenAPI](phase-7/openapi.json) · [Kịch bản dùng thử](phase-7/NGHIEM-THU.md)

**Trạng thái** — Đã triển khai cục bộ và kiểm tra kỹ thuật. Còn kiểm tra trên điện thoại thật và ghi nhận trải nghiệm của hai vai trò. Chưa có quyết định nghiệm thu chính thức.

## Hai vai trò trên toàn hệ thống

| Thao tác | Người tham gia | Quản trị viên |
| --- | --- | --- |
| Tạo phiên, nộp, sửa thông tin và gửi bản mới | Của mình | Của người đã ghi danh, kể cả khi họ chưa có tài khoản |
| Phiếu trước và sau | Tự điền và ghép với phiên | Không điền hộ, không đọc trực tiếp phiếu cá nhân qua API khảo sát |
| Xem kết quả, so sánh và xuất | Trong phạm vi cá nhân | Theo người hoặc nhóm trong nghiên cứu |
| Duyệt, chọn kết quả chính thức và cách ly phiên | Không | Có |
| Quản lý nghiên cứu, hồ sơ, tài khoản, lịch và phương pháp | Không | Có |

Migration [007](../server/migrations/007_two_roles.sql) thu hồi phiên đăng nhập và phân công cũ, khóa tài khoản Nhân viên, giữ liên kết đến người tạo dữ liệu. Không tự cấp quyền quản trị. API không còn thao tác cấp phân công. [Kết quả nâng cấp thử](evidence/phase-7-upgrade.json) xác nhận tài khoản cũ không đăng nhập hoặc kích hoạt lại được. Mật khẩu của tài khoản còn dùng được giữ nguyên. Tài liệu Phase 2–6 là lịch sử thiết kế.

## Cài và trình diễn

Xem [cách chạy Docker](../README.md). Lần đầu cần Internet để lấy image, gói Python, phông chữ và thư viện giao diện. Cấu hình mẫu nằm trong [tệp ví dụ](../.env.example). Chạy `python tools/docker_setup.py` để tự tạo bí mật nếu chưa có `.env`. Sau khi khởi động, db và web phải healthy, init thoát mã 0, verifier và analysis đang chạy. Tài khoản tạo lúc cài ở `.local/docker/accounts.txt`. Đổi mật khẩu trong menu tài khoản, giữ kín tệp này vì nó chỉ chứa giá trị ban đầu.

1. Đăng nhập `p01`, chọn **Thử nghiệm âm thanh** (UTT), **Lịch đo** và ngày 29/10/2026. Vào **Khảo sát** và điền phiếu trước, ví dụ lúc 21 giờ 45. Tạo Focus từ 22 giờ đến 22 giờ 01, không âm thanh. Chọn **Nộp tệp** với [Focus bốn dòng](phase-7/focus-demo.csv).
2. Chờ xác minh, kiểm tra và phân tích nền. Trong **Xem kết quả**, đối chiếu 4 dòng và đồ thị hai kênh. Gửi phiếu sau Focus, liên kết đúng lần đo. Phiếu trước có thể dùng lại khi nằm trong sáu giờ trước lúc bắt đầu. Sau khi sửa giờ, kiểm tra yêu cầu ghép lại.
3. Đăng nhập `admin`, chọn **P01** và tạo Sleep có âm thanh từ 23 giờ 59 cùng ngày đến 0 giờ 01 hôm sau. Đánh dấu **Kết thúc vào hôm sau**, nộp [Sleep bốn dòng](phase-2/sleep-4.csv). Kiểm tra hai phiên cùng ngày bắt đầu. Người nộp Sleep là admin. P01 tự điền phiếu sau Sleep. P02 không thấy phiên của P01.
4. Quản trị viên kiểm tra phiên bản dữ liệu và cảnh báo. Chọn **Chấp nhận**, ghi lý do, sau đó **Chọn làm kết quả chính thức** và ghi lý do chọn cho từng phiên. Trong **Tổng quan**, chọn khoảng ngày có dữ liệu, chọn các kết quả và xuất CSV, XLSX hoặc PDF. Tải tại **Tệp đã yêu cầu**. Đối chiếu [CSV đã xuất trong buổi diễn tập](phase-7/report-demo.csv). Mã phiên, mã lần chạy và giờ lập thay đổi theo lần chạy.
5. Khi gián đoạn tải, mở lại đúng phiên và chọn lại cùng tệp để tiếp tục. Với lỗi thiếu cột, đọc lý do rồi nộp bản mới. Nếu gán nhầm người, quản trị viên cách ly phiên, ghi lý do, tạo phiên đúng và nộp lại. Không sửa người sở hữu tệp cũ.

## Đối chiếu kế hoạch kiểm thử

Lượt cuối chạy **37 bài tự động đạt** trong 181,52 giây, không bỏ qua bài nào. Starlette cảnh báo về thư viện HTTP của bộ kiểm thử. Số bài tự động không tương ứng một đối một với [40 ca nghiệm thu](09-TEST-PLAN.md). Đã sửa kỳ vọng của KT-31 vì lưu trữ phiên hủy ngay báo cáo chờ. Một lượt Chrome hết thời gian chờ hộp chọn tệp. Bài thử hiện lắng nghe sự kiện từ lúc mở trang và đã qua cả hai trình duyệt.

| Ca | Kết quả và phạm vi bằng chứng |
| --- | --- |
| KT-01–02 | [Khảo sát mẫu](00-SAMPLE-DATA.md) và [mốc tham chiếu](evidence/sample-profile.json) từ Phase 1 |
| KT-03–04 | [Kiểm tra thiết kế trước đây](phase-2/verification.md). Luồng hai vai trò hiện hành được thử lại trong ứng dụng qua KT-34 và KT-35 |
| KT-05–10 | [Tài khoản, ghi danh, lịch, khóa quyền và phiếu](../tests/test_phase3.py). Có kiểm tra từ chối tạo vai trò cũ |
| KT-11–17 | [Tệp và tải tiếp](../tests/test_phase4.py), [trình duyệt](../tests/test_browser_upload.py), gồm tệp Sleep lớn |
| KT-18–26 | [Kiểm tra, phân tích, SART và đồ thị](../tests/test_phase5.py) cùng [đối chiếu hai mẫu](evidence/phase-5-benchmark.json) |
| KT-27–33 | [Duyệt, chọn, xuất, thu hồi báo cáo và cách ly](../tests/test_phase6.py), [thao tác Tổng quan và tải PDF](../tests/test_browser_reporting.py) |
| KT-34 | Đạt trên dữ liệu giả lập. P01 nộp Focus, admin nộp Sleep qua đêm cho P01, duyệt và xuất cả hai. Kiểm tra lại chủ sở hữu, người nộp và phạm vi P02 sau khôi phục |
| KT-35 | Đạt phần tự động với [Chrome 159, 1280 px](evidence/phase-7-keyboard-1280.json) và [Edge 159, 375 px](evidence/phase-7-keyboard-375.json). Dùng bàn phím tạo phiên, sửa tệp rỗng, nộp, xem và phóng to. Màn hình hẹp được mô phỏng trên máy tính. Còn thử trên điện thoại thật |
| KT-36–37 | Xem số đo dưới đây |
| KT-38 | [Cài mới, ngắt tiến trình, phục hồi và đổi phiên bản](evidence/phase-7-drill.json) đạt trên Docker với dữ liệu giả lập |
| KT-39 | Các kiểm tra cấu hình, quyền, yêu cầu thiếu mã CSRF, nhật ký thao tác và nội dung log trong [kịch bản đã chạy](../tools/drill_phase7.py) đạt trong phạm vi mẫu |
| KT-40 | Chờ [biên bản phản hồi thực tế](phase-7/NGHIEM-THU.md) của Người tham gia và Quản trị viên |

## KT-36 · Tốc độ đọc dữ liệu

[Máy thử](evidence/phase-7-final-host.json) dùng Windows 11, 12 luồng CPU, RAM 15,7 GiB, Python 3.12.16 và PostgreSQL 18.3 chạy trực tiếp trên máy. 20 tài khoản quản trị thử riêng luân phiên đọc ba API trên hai phiên, tối đa khoảng một yêu cầu mỗi giây mỗi tài khoản. Mỗi lượt làm nóng 60 giây rồi đo 300 giây. p95 là thời gian mà 95% yêu cầu hoàn thành trong khoảng đó hoặc nhanh hơn. Mục tiêu từng API dưới 1.000 ms.

| Lượt | Lịch (ms) | Danh sách (ms) | Chi tiết (ms) | Tổng yêu cầu | Lỗi từng API |
| --- | ---: | ---: | ---: | ---: | --- |
| 0.6.0, [rảnh](evidence/phase-7-idle.json) | 834,23 | 747,86 | 789,44 | 5.914 | 0% |
| 0.6.0, chạy Sleep | 955,93 | 1.006,31 | 892,52 | 5.879 | 0% |
| 0.7.1, rảnh | 105,53 | 111,52 | 108,82 | 5.960 | 0% |
| 0.7.1, chạy Sleep | 100,81 | 108,78 | 104,39 | 5.960 | 0% |

Cả hai lượt bản 0.7.1 đều đạt. Mỗi lượt có 1.987 yêu cầu lịch, 1.987 yêu cầu danh sách và 1.986 yêu cầu chi tiết.

Bản 0.6.0 ghi nhận p95 danh sách khi xử lý Sleep là 1.006,31 ms, vượt mục tiêu. Bản mới dùng lại kết nối PostgreSQL, từ 2 đến 12 kết nối cho tiến trình web. Đây là các phép đo cục bộ với tập dữ liệu nhỏ, có tác vụ khác cùng chạy. Không suy ra năng lực máy chủ triển khai thực tế từ chênh lệch này. Xem số liệu gốc [trước khi sửa](evidence/phase-7-busy.json), [bản mới khi rảnh](evidence/phase-7-final-idle.json) và [khi chạy Sleep](evidence/phase-7-final-busy.json).

## KT-37 · Phân tích Sleep

Mỗi lượt dùng tiến trình riêng đọc lại cùng tệp. [Kết quả chi tiết](evidence/phase-7-final-sleep.json) khớp SHA-256, 6.319.250 dòng, số lần xuất hiện từng mã, thống kê hai kênh và kích thước tín hiệu. Mỗi kênh trả 5.000 khoảng min–max, phần JSON đồ thị lần lượt 581.152 và 581.345 byte. RAM tính theo bộ nhớ thường trú của tiến trình xử lý, gồm mức đỉnh Windows ghi nhận. Mục tiêu dưới 1.024 MiB mỗi tác vụ.

| Lượt | Kiểm tra (giây) | Phân tích (giây) | Đồ thị (giây) | RAM đỉnh (MiB) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 46,599 | 23,132 | 0,264 | 202,8 |
| 2 | 48,980 | 22,922 | 0,398 | 202,8 |
| 3 | 44,077 | 20,449 | 0,259 | 202,8 |
| 4 | 43,838 | 21,130 | 0,235 | 203,0 |
| 5 | 45,986 | 38,119 | 0,643 | 202,7 |

Cả năm lượt đạt. Thời gian trên không gồm tải tệp lên máy chủ.

<a id="backup"></a>
## KT-38 · Sao lưu và khôi phục

Chỉ thực hiện trong cửa sổ bảo trì. Chờ tác vụ và lượt tải đang hoạt động kết thúc, dừng các dịch vụ ghi, giữ db đang chạy. Chọn thư mục mới mỗi lần. Ví dụ cho PowerShell từ thư mục gốc với Docker Compose mặc định và Python 3.12.

```powershell
docker compose stop web analysis verifier
python -m tools.recovery backup .local/backups/snapshot-01
docker compose up -d --wait
```

Kiểm tra mã thoát và tệp `manifest.json` trước khi coi sao lưu thành công. Nếu lỗi, bật lại các dịch vụ trên phiên bản đang dùng, xử lý nguyên nhân rồi tạo bản mới. Giữ cả `db.dump`, `objects.tar` và manifest trên nơi lưu trữ riêng được mã hóa. Sao lưu chứa dữ liệu thử nghiệm và mật khẩu dạng băm. Kiểm tra hash chỉ phát hiện sai khác so với manifest, cần bảo vệ cả manifest và chỉ dùng bản tin cậy.

Khôi phục sang một dự án mới trên cổng trống. Công cụ kiểm tra tệp, yêu cầu kho và cơ sở dữ liệu trống, đối chiếu SHA-256 sau nhập và thu hồi phiên đăng nhập cũ. Mật khẩu tài khoản ứng dụng vẫn là mật khẩu tại mốc sao lưu. Ghi lại tên dự án in sau `New local project`.

```powershell
python -m tools.recovery restore .local/backups/snapshot-01 --port 18713
```

Mở [bản khôi phục](http://127.0.0.1:18713/), thử đăng nhập mới, kiểm tra phiên, tệp gốc, đồ thị, quyền và tải báo cáo. Đặt biến dưới đây bằng tên dự án vừa in để xem dịch vụ và dừng bản khôi phục sau khi thử.

```powershell
$project = Read-Host "Tên dự án khôi phục pulse7..."
docker compose -p $project --env-file ".local/$project/compose.env" ps -a
docker compose -p $project --env-file ".local/$project/compose.env" stop
```

**Quay lại phiên bản trước.** Trước khi nâng cấp, lưu mã nguồn, cấu hình riêng, gắn thẻ image cũ bằng `docker image tag pulselab3-web:local pulselab3-web:before-upgrade` và sao lưu. Nếu cần quay lại, dừng ghi, lưu riêng trạng thái hiện tại và thử lệnh restore với `--image pulselab3-web:before-upgrade` trên cổng khác. Xác minh tương thích và quyền trước khi cho truy cập. Không hạ schema trực tiếp. Phiên bản 0.6.0 có giao diện phân quyền cũ, chỉ dùng để kiểm tra trên bản cô lập. Bản sao trước migration có thể chứa tài khoản cũ còn hiệu lực. Luôn áp dụng lại 007 và xác nhận hai vai trò trước khi mở phục vụ. Khi chuyển môi trường, đối soát dữ liệu phát sinh sau mốc sao lưu.

**Kết quả diễn tập.** Với image đã xây dựng và hai phiên giả lập, khởi tạo 15,22 giây, sao lưu 4,89 giây, phục hồi 20,65 giây. Đã đối chiếu 5 đối tượng gồm hai CSV, hai tệp tín hiệu và báo cáo. Tiến trình kiểm tra bị ngắt sau khi nhận việc, lần xử lý thứ hai hoàn thành. Trong bản phục hồi riêng, chuyển về 0.6.0 mất 13,77 giây và trở lại 0.7.1 mất 10,20 giây. Các mốc này phụ thuộc vào máy và dung lượng dữ liệu.

## Chạy lại kiểm thử trên Windows

Dùng môi trường phát triển riêng, không đặt `DATABASE_URL`. Cần Python 3.12, Node.js 22, PostgreSQL 18 (hoặc đặt `PGBIN` đến thư mục bin), Chrome và Edge. Các bài thử tạo schema tạm trên cụm cục bộ cổng 59643. Thực hiện trong bản giải nén riêng để giữ bằng chứng của lượt trước.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
.venv/Scripts/python.exe manage.py setup
$env:PULSE_BROWSER = "C:/Program Files/Google/Chrome/Application/chrome.exe"
$env:PULSE_EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
$env:PULSE_EVIDENCE = "1"
.venv/Scripts/python.exe -m pytest -q tests
```

Không có `PULSE_SAMPLE` thì bỏ qua bài tải tệp lớn và dùng mẫu nhỏ cho trình duyệt. Để đo đủ, đặt `PULSE_SLEEP_DIR` là thư mục chứa CSV gốc được phép sử dụng và `PULSE_SAMPLE` là đường dẫn tệp như dưới đây. Dữ liệu thô không nằm trong gói bàn giao.

```powershell
$env:PULSE_SLEEP_DIR = "D:/sample"
$env:PULSE_SAMPLE = Join-Path $env:PULSE_SLEEP_DIR "2026-10-29_225727_sleep_sound_raw.csv"
.venv/Scripts/python.exe -m pytest -q tests
.venv/Scripts/python.exe -m pytest -q -s tests/measure_phase7.py
.venv/Scripts/python.exe manage.py stop
```

Để lặp diễn tập, gắn thẻ image hiện tại `pulselab3-web:0.7.1`, chuẩn bị image cũ đã kiểm tra và truyền tên image cũ vào `python -m tools.drill_phase7` hoặc `python -m tools.upgrade_phase7`. Chạy bằng Python của môi trường đã cài thư viện. Các công cụ dùng dự án Docker riêng và dừng dịch vụ thử khi xong.

## Giới hạn trước khi thu thật

- Cần hoàn tất KT-35 và KT-40. Bộ câu hỏi, quy trình đồng ý, quyền truy cập, thời hạn lưu giữ và xóa dữ liệu cần đơn vị thử nghiệm xác nhận.
- Hiện chạy HTTP trên loopback. Trước khi mở ra mạng cần TLS, quản lý bí mật, hạn chế truy cập, giám sát và diễn tập khôi phục theo dung lượng thực tế.
- Các kết quả mô tả dựa trên dữ liệu đo. Chờ xác nhận quy ước thời gian, bảng mã và công thức trước khi tính điểm Focus, Sleep hoặc thời lượng theo trạng thái. Chỉ số chưa tính được được ghi rõ lý do, không thay bằng số 0.
- [OpenAPI](phase-7/openapi.json) xuất từ FastAPI. Một số cấu trúc động cần đọc kèm mã xử lý và kiểm thử. Bản ZIP lược bỏ liên kết nguồn Drive riêng, đường dẫn cá nhân, bí mật, dữ liệu gốc và các bản sao lưu.
