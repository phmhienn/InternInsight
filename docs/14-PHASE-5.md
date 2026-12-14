# Phase 5 · Kiểm tra và phân tích theo phiên

> Tài liệu lưu theo phiên bản cũ. Từ [Phase 7](16-PHASE-7.md), website chỉ có Người tham gia và Quản trị viên. Quản trị viên đảm nhiệm việc nộp thay, duyệt và xuất báo cáo.

Phiên bản 0.5.0, ngày 15/12/2026. Kết quả ở giai đoạn này là thống kê mô tả chưa duyệt. Mở [PulseLab](http://127.0.0.1:8713/) trên máy chạy Docker. Tài khoản thử nằm trong `.local/docker/accounts.txt`. Xem [cách khởi động và tải tiếp](13-PHASE-4.md).

## Dùng thử trong vài phút

1. Đăng nhập bằng `p01`, mở nghiên cứu UTT trong **Lịch đo**, chọn một ngày và tạo phiên Sleep. Nhập giờ bắt đầu 23:59, kết thúc 00:00 và chọn **Kết thúc vào hôm sau**.
2. Nhấn **Nộp tệp** và chọn [sleep-4.csv](phase-2/sleep-4.csv). Chờ xác minh rồi mở **Xem kiểm tra và phân tích**. Có thể đóng trang sau khi máy chủ đã nhận đủ dữ liệu.
3. Mở lại đúng ngày bắt đầu, chọn **Xem kết quả**. Kết quả mong đợi là 4 dòng, 2 cặp giờ trùng, khoảng đồng hồ 0,002 giây, trung bình ch1 bằng 0, RMS ch1 bằng 3 và RMS ch2 xấp xỉ 2,828427.
4. Thử **Phóng to** hoặc nhập số thứ tự mẫu đầu và cuối. Bảng thống kê phía dưới vẫn tính cho toàn phiên. Dùng **Toàn bộ** để trở lại.
5. Nộp [sleep-missing-ch2.csv](phase-2/sleep-missing-ch2.csv) thành bản mới. Xem các đầu vào trong **Kết quả phiên đo**, hoặc chọn dùng bản mới kèm lý do trong **Tệp và phiên bản**. Lỗi thiếu ch2 chặn phân tích. Nộp bản sửa hoặc chọn lại bản hợp lệ. Các phiên bản trước vẫn đọc được.
6. Dùng phiên Focus để thử CSV tín hiệu có cột focus. Với bài SART2, chọn loại CSV **Bài kiểm tra SART2** trong cùng phiên Focus. Ảnh và SART2 nằm riêng, không thay CSV tín hiệu đang chọn.

**Check data** và **Analyze data** trả lại tác vụ hiện có khi đầu vào không đổi. Sau khi cập nhật thông tin phiên, hệ thống dùng phiên bản mới và tạo tác vụ mới. Trường hợp đã hủy hoặc hết lần thử do lỗi hạ tầng, dùng **Thử lại** và ghi lý do. Chỉ người có quyền trên phiên được thao tác. Nhân viên cần quyền tải lên. Người tham gia chỉ yêu cầu xử lý khi nghiên cứu đang mở.

## Hiểu kết quả

| Trạng thái | Cách đọc và xử lý |
| --- | --- |
| Đã nộp CSV | Đủ byte và SHA-256 khớp. Phiên được tính một lần trên lịch dù có nhiều bản. |
| Đạt kiểm tra | Đạt quy tắc kỹ thuật của dữ liệu mô tả. Chưa kết luận về chất lượng giấc ngủ hoặc khả năng tập trung. |
| Có cảnh báo | Xem ví dụ theo cột và số dòng CSV. Thống kê dùng riêng các ô số hợp lệ ở từng kênh. Thiếu mốc giờ thì bổ sung thông tin phiên. |
| Bị chặn | Sai cấu trúc, mã hóa, số trường, loại phiên hoặc tệp không toàn vẹn. Sửa tệp và nộp bản mới. Không tạo phân tích cho lần kiểm tra này. |
| Chưa duyệt | Chưa có quyết định chuyên môn. Các thao tác duyệt và xuất báo cáo thuộc Phase 6. |

- Mỗi dòng là một mẫu. Hỗ trợ UTF-8 có hoặc không BOM, dấu phẩy, 9 cột theo thứ tự `time,ch1,ch2,sensor,x,y,z,battery,focus` hoặc thay cột cuối bằng `stage`. Mỗi bản ghi nằm trên một dòng, tối đa 8.192 byte. Mỗi cột mã được lưu tối đa 1.024 giá trị khác nhau, mỗi mã tối đa 48 ký tự. Tệp rỗng bị chặn ngay khi nộp.
- Thời gian có dạng HH:mm:ss.SSS. Hệ thống giữ nguyên thứ tự kể cả dòng giống hệt. Bước lùi trên 12 giờ là ứng viên qua đêm. Chỉ tính khoảng đồng hồ khi có ngày, múi giờ, cả hai mốc, không sai giờ hoặc lùi bất thường, tối đa một lần qua đêm và ngày giờ khớp. Mỗi mốc được lệch dưới 60 giây vì biểu mẫu nhập đến phút. Khi độ lệch UTC thay đổi trong phiên, cần xác minh riêng. Khoảng này không thể hiện thời lượng ngủ.
- Ô trống, chữ, NaN, vô cực hoặc trị tuyệt đối lớn hơn 10¹⁴⁰ được loại khỏi phép tính liên quan. Giới hạn cuối phòng tràn số khi bình phương. Báo cáo đếm lỗi và giữ tối đa 20 ví dụ mỗi loại trên mỗi cột. Kênh không có số hợp lệ trả giá trị null và lý do. Không thay ô lỗi bằng 0.
- Tính min, max, trung bình, độ lệch chuẩn tổng thể và RMS trên ch1, ch2 theo khối 32.768 dòng, không lọc tín hiệu. Phân bố focus, stage, sensor và battery dùng mã như trong CSV, mẫu số là tổng số dòng. Điểm Focus, Sleep và thời lượng nhãn có trạng thái `NOT_COMPUTABLE` khi thiếu phương pháp, bảng mã và cơ sở thời gian.
- Mỗi đồ thị dùng tối đa 600 nhóm trên giao diện, API giới hạn 5.000 nhóm mỗi kênh. Mỗi nhóm giữ min, max, trung bình và số ô hợp lệ. Nhóm không có dữ liệu để trống. Giao diện đánh số từ 1, API từ 0, hai đầu vùng đều được tính. Thu phóng đọc lại đúng vùng trên tệp hai kênh đã lưu.
- Phiếu trước và sau chỉ hiển thị trong tài khoản người tham gia, theo liên kết rõ ràng với phiên. Độ thay đổi tập trung lấy mức hiện tại sau bài trừ mức trước bài, giữ riêng câu hỏi trong bài. Trạng thái thiếu, chưa ghép hoặc liên kết cũ không sinh chênh lệch giả. Tóm tắt được tính khi đọc, kèm mã phiên bản hai phiếu. Khi sửa phiếu, kết quả tín hiệu vẫn giữ nguyên. Bảng nền đủ 12 câu mới có trung bình.
- SART2 có giới hạn 10 MiB. Chỉ nhận vào phiên Focus. Tách luyện tập và dòng rating khỏi mẫu số chính. Tính đúng theo status và phản hồi phím, đếm bỏ sót và nhấn nhầm. Thời gian phản hồi tính trung bình từng khối có số dương rồi lấy trung bình các khối, chuyển giây sang ms. Điểm tự chấm được tính riêng. Giữ cách cũ gồm cả dòng rating để đối chiếu theo [khảo sát UTT](11-UTT-SURVEYS.md). Không tự ghép dữ liệu từ tên tệp hoặc từ Drive.

## Vận hành và API

```powershell
python tools/docker_setup.py
docker compose up -d --build --wait
docker compose ps -a
docker compose logs --tail=30 analysis verifier
```

Giữ nguyên volume PostgreSQL và kho tệp. Migration 004 và 005 bổ sung dữ liệu phục vụ hàng đợi và SART2. Dịch vụ verifier xác minh từng tệp và tính SART2. Dịch vụ analysis xử lý hàng đợi QC và ANALYSIS, mỗi lần nhận một tác vụ. Khi chạy trực tiếp, `manage.py start` mở cả hai tiến trình. Không chạy đồng thời hai bản web trên cổng 8713.

Các tác vụ dùng khóa theo phiên bản tệp, phiên bản thông tin và cấu hình. Tác vụ QC thành công không bị chặn sẽ xếp hàng phân tích trong cùng giao dịch khi bật tự động. Worker giữ quyền xử lý 90 giây, gia hạn định kỳ khi đọc, giới hạn 30 phút cho mỗi lần xử lý. Khi bị gián đoạn, tác vụ được nhận lại khi hết hạn. Lỗi hạ tầng tự thử tối đa ba lần. Hủy vô hiệu hóa quyền ghi của lần chạy cũ. Tệp đồ thị có đường dẫn riêng theo lần chạy, lưu ngoài thư mục web. Tiến trình dọn tệp thất bại sau khi đối chiếu cơ sở dữ liệu.

Các đường dẫn sau dùng tiền tố `/api/v1`. Đọc kết quả theo đúng quyền của phiên. Ghi dữ liệu cần cookie, Origin, CSRF và khóa chống gửi lặp.

| Đường dẫn | Mục đích |
| --- | --- |
| GET `/sessions/{id}/runs`, `/runs/{id}` | Xem lịch sử đầu vào, trạng thái, tiến độ, phiên bản cũ. |
| POST `/datasets/{id}/check`, `/datasets/{id}/analyze` | Dùng sessionRevisionId và profileId. Phân tích cần thêm qcRunId cùng đầu vào. |
| GET `/runs/{id}/qc-report`, `/runs/{id}/results` | Xem lỗi, giới hạn tính toán, thống kê và nguồn kết quả. |
| GET `/runs/{id}/signal?channel=ch1&axis=sampleIndex&from=0&to=3&maxBuckets=4` | Đọc vùng tín hiệu. Trục thời gian thực chưa được xác nhận. |
| POST `/runs/{id}/cancel`, `/runs/{id}/retry` | Hủy hoặc chạy lại với trường reason. |
| GET `/sessions/{id}/survey-summary`, `/sessions/{id}/sart` | Tóm tắt phiếu cá nhân và kết quả riêng từng tệp SART. |
| POST `/sessions/{id}/archive`, `/sessions/{id}/quarantine` | Loại khỏi lịch và ngừng tác vụ. Chỉ quản trị viên được cách ly. |

## Đối chiếu dữ liệu mẫu

Đã đối chiếu hai mã SHA-256, toàn bộ phân bố mã và các số đếm với [hồ sơ mẫu](evidence/sample-profile.json). [Kết quả đo trên máy](evidence/phase-5-benchmark.json) dùng thư mục tạm. Các mốc ngày giờ trong bài đo được đặt theo dữ liệu tham chiếu để kiểm tra thuật toán. Thời gian không gồm tải lên, giao tiếp API và chờ hàng đợi.

| Mẫu | Dòng | Cặp trùng giờ | Qua đêm dự kiến | QC | Phân tích | Bộ nhớ đỉnh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Focus | 156.825 | 113.627 | 0 | 1,30 s | 0,57 s | 55,3 MiB |
| Sleep | 6.319.250 | 4.447.410 | 1 | 51,83 s | 20,13 s | 203,5 MiB |

Đối chiếu 32 tệp SART2 tại máy với hàm sart của [công cụ khảo sát](../tools/audit_utt.py) khớp số lượt, số đúng, độ chính xác, thời gian phản hồi, tự chấm và hai giá trị đối chiếu cách cũ. Đây là số tệp, không phải số người độc lập.

## Chạy kiểm thử

**Kết quả ngày 15/12/2026** gồm 17 bài kiểm thử hồi quy và trình duyệt đạt trong lượt chạy chung, 9 bài Phase 5 đạt khi chạy lại sau khi chuyển thư mục tạm sang vùng riêng tự dọn. Tổng cộng 26 bài đạt. Thư viện Starlette có cảnh báo về việc dùng HTTPX trong TestClient. Đã kiểm tra riêng luồng nộp CSV Focus, QC, phân tích, đọc trung bình và cực trị trong Docker bằng giao dịch tự hoàn tác. Vite build và Ruff đều qua.

Chuẩn bị môi trường Python, PostgreSQL và Chrome theo [Phase 4](13-PHASE-4.md). Đặt PULSE_BROWSER trỏ tới Chrome và PULSE_SAMPLE trỏ tới tệp Sleep mẫu để bật kiểm thử đầy đủ. Dùng thư mục chứa cả hai CSV ban đầu cho bài đo KT-21.

```powershell
.venv/Scripts/python.exe -m pip install -r requirements.txt playwright psutil
npm --prefix web ci
npm --prefix web run build
.venv/Scripts/python.exe manage.py setup
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m tools.benchmark_phase5 "D:/sample"
.venv/Scripts/python.exe manage.py stop
```

[Kiểm thử Phase 5](../tests/test_phase5.py) bao phủ KT-18 đến KT-20, KT-22 đến KT-26, phân quyền, SART2 và thay đổi phiếu. [Kiểm thử Chrome](../tests/test_browser_upload.py) thử ngắt mạng, tải tiếp, rời trang khi xử lý, mở lại và thu phóng. KT-24 mô phỏng hết hạn quyền giữ tác vụ và lần cũ ghi muộn. Chưa thử cắt điện máy chủ, nhiều người nộp đồng thời hoặc phục hồi toàn bộ kho từ bản sao lưu.
