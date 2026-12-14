# Quy trình kiểm tra và phân tích dữ liệu

## 1. Hai loại đầu ra

**Báo cáo kỹ thuật** trả lời dữ liệu có cấu trúc gì, đủ thông tin nào, khoảng thời gian nào và có những bất thường quan sát được. **Báo cáo Focus/Sleep** tính các chỉ số theo một phương pháp được công bố và có đủ đầu vào. Kết quả không tính được có `value=null`, `status=NOT_COMPUTABLE`, `reasonCode` rõ ràng, không dùng 0 hoặc bịa điểm.

Hai schema khởi tạo là `focus-raw-v1` và `sleep-raw-v1`, dựa trên mẫu đã đọc; chúng mô tả cột/kiểu, chưa tự chứa ý nghĩa sinh lý. Cấu hình schema, mapping và pipeline đã dùng đều bất biến; thay đổi tạo phiên bản mới.

## 2. Pipeline xử lý

1. Xác minh object hoàn chỉnh, dung lượng, SHA-256 và quyền sở hữu. Input được định danh bằng object ID bất biến và hash server tính.
2. Parse CSV theo stream/chunk, bảo toàn số thứ tự dòng. Kiểm tra header/kiểu/finite, không im lặng bỏ dòng parse lỗi.
3. Kiểm tra thời gian và metadata; xác định các khả năng tính: row statistics, timeline, label duration, signal features, domain score.
4. Lưu QC report bất biến với số lượng và tối đa 20 ví dụ lỗi/loại; tệp lỗi chi tiết nếu cần phải giới hạn kích thước và quyền.
5. Nếu cấu trúc đủ: tự tạo analysis run cho nhóm chỉ số được phép. Dữ liệu thiếu mapping vẫn có thể trả thống kê theo mã nguyên gốc.
6. Sinh bảng chỉ số, artifact timeline/downsample, giới hạn áp dụng và provenance. Commit kết quả nguyên tử; chỉ đánh dấu SUCCEEDED sau khi mọi artifact được xác nhận.
7. Review kết quả, giữ ngày/người/lý do. Nếu input hay cấu hình đổi, chạy mới; không cập nhật nội dung kết quả cũ.

Worker không chạy script, pickle, macro hoặc URL do người upload cung cấp. Thuật toán nằm trong registry do admin triển khai và cho phép; người dùng chỉ chọn cấu hình đã đăng ký.

## 3. Quy tắc Check data

| Nhóm | Kiểm tra | Xử lý |
| --- | --- | --- |
| STRUCTURE | Tệp rỗng, header trùng/thiếu, số cột, UTF-8, delimiter, CSV lỗi | BLOCKED cho phân tích nội dung; vẫn trả báo cáo lỗi |
| NUMERIC | Không parse được, NaN, Infinity, ô trống | Đếm theo cột/dòng; chặn chỉ số phụ thuộc; chỉ loại theo policy tường minh |
| TIME | HH:mm:ss.SSS, timestamp lùi/trùng, khoảng cách, qua đêm | Báo đặc điểm; không tự dedup hoặc sort lại |
| METADATA | Thiếu ngày/múi giờ, start/end không khớp, schema sai loại | Chặn chỉ số thời gian bị ảnh hưởng, yêu cầu xác nhận |
| LABEL | Tập mã lạ, mapping thiếu, mã unknown | Giữ nguyên mã, không gán vào Awake/Deep hay Distracted |
| SENSOR | Phân bố mã sensor, pin, ch1/ch2, x/y/z | Chỉ áp ngưỡng tiếp xúc/bão hòa/chuyển động khi có quy ước thiết bị |
| COVERAGE | Đoạn thiếu, thời gian hợp lệ, độ bao phủ nhãn | Chỉ tính khi có cơ sở thời gian; luôn nêu mẫu số |

Tín hiệu có trị tuyệt đối lớn hoặc ch1 chạm biên quan sát nhiều lần chỉ là gợi ý kiểm tra, chưa tự kết luận nhiễu hoặc clipping. Nếu schema sau này xác định battery là phần trăm thì mới áp ngưỡng 0–100.

QC được phân loại PASS/WARN/BLOCKED theo policy phiên bản. `capabilities` trả riêng, ví dụ `{rowStatistics:true, clockSpan:true, stageDurations:false, domainScore:false}`. Một QC WARN không có nghĩa mọi chỉ số đều dùng được.

## 4. Trục thời gian

- Lưu `rawTime`, `rowIndex` và mọi ngày suy ra riêng; không thay CSV gốc.
- Ngày bắt đầu lấy từ metadata đã xác nhận, múi giờ IANA. Filename chỉ gợi ý; đối chiếu cả raw time đầu với startedAt.
- Bước lùi > 12 giờ là **ứng viên** qua nửa đêm. Chỉ cộng ngày khi start/end đã xác nhận phù hợp với độ dài phiên; nếu còn nhập nhằng, clock span không sẵn sàng. Bước lùi nhỏ, reset thiết bị hoặc nhiều lần qua đêm cần xử lý riêng, không tự coi là ngày mới.
- Timestamp trùng giữ nguyên thứ tự. Không chia khoảng cách sang timestamp tiếp theo cho từng dòng trong nhóm vì sẽ cộng trùng thời lượng.
- Nếu thiết bị xác nhận sample rate đều và không mất mẫu, có thể xây trục sampleIndex/fs; nếu timestamp là thời gian gói thì cần packet size, sequence hoặc quy tắc timestamp để tái tạo. Khi thiếu các thông tin này, chỉ vẽ tín hiệu theo sampleIndex và hiển thị clock span riêng.
- `observedClockSpan = timestamp cuối − timestamp đầu` sau xác nhận ngày. Chỉ số này không bằng tổng thời gian ngủ, thời gian tín hiệu sạch hay thời lượng cuối cùng bao gồm mẫu cuối.

Không suy sample rate chuẩn bằng số dòng/chênh lệch timestamp rồi dùng như thông số thiết bị. Có thể hiển thị tỷ lệ quan sát để kiểm tra, nhưng không dùng thay sample rate được cấu hình.

## 5. Chỉ số bản đầu

| Chỉ số | Công thức/đầu vào | Có thể tính trên mẫu hiện tại? |
| --- | --- | --- |
| Số dòng | Đếm record không tính header, tách dòng lỗi | Có |
| Tỷ lệ ô không hợp lệ | Số ô lỗi cột / tổng record có cấu trúc × 100 | Có, nêu số lượng và mẫu số |
| Min/max/mean/std ch1/ch2 | Chỉ số hữu hạn; dùng mean/variance tích lũy theo chunk, std population ddof=0 | Có, đơn vị gốc chưa biết |
| RMS ch1/ch2 | sqrt(Σx²/N), giá trị raw chưa lọc | Có; không gọi là công suất sinh lý |
| Số dòng theo mã | Counter(focus/stage/sensor), tỷ lệ theo số dòng | Có, không đổi thành tỷ lệ thời gian |
| Khoảng đồng hồ | Trục thời gian đã xác nhận ngày | Có điều kiện; profile mẫu chỉ nêu giả định qua đêm |
| Thời lượng nhãn | Tổng độ dài các interval hợp lệ của từng nhãn | Chưa, cần mapping và cơ sở thời gian |
| Coverage nhãn | Thời lượng nhãn đã xác định / thời lượng quan sát đủ điều kiện | Chưa đủ thông tin |
| Điểm Focus/Sleep | Công thức hoặc mô hình có phiên bản và kiểm chứng | Chưa có công thức |

Chỉ số mẫu số bằng 0 trả null. Report ghi raw/clean, số mẫu dùng/bỏ, đơn vị, công thức, phiên bản và mọi bước lọc. Nếu chuẩn hóa/lọc tín hiệu sau này, tạo artifact mới kèm tham số, không ghi đè raw.

## 6. Phân tích Focus và Sleep sau khi chốt quy ước

**Focus:** phân bố Distracted/Focus/Deep Focus, tổng thời gian chú ý và đoạn tập trung liên tục dài nhất chỉ được tính nếu đầu vào/mô hình thật sự phân biệt đủ ba mức. Tổng attention = Focus + Deep Focus theo định nghĩa được xác nhận. Không thể khôi phục ba mức chỉ bằng tự đổi hai mã -1/1.

**Sleep:** Awake/REM/Light/Deep là các nhãn đích đề xuất, chưa gắn với mã 0–3. Tổng thời gian ngủ có thể định nghĩa REM + Light + Deep khi mapping đã xác nhận; tổng quan sát phải gồm Awake, unknown và gap tách biệt. Sleep onset cần mốc bắt đầu và quy tắc “bắt đầu ngủ” (ngưỡng liên tục/hysteresis) được chốt; không lấy nhãn ngủ đầu tiên rồi mặc định đúng phương pháp ứng dụng.

Khi có interval đáng tin cậy, dùng `[start,end)` và giữ đoạn unknown/gap; chỉ tính đến end của đoạn đã biết, không kéo nhãn qua khoảng mất tín hiệu. Thời lượng nhãn chính + unknown + gap phải đối soát được với mẫu số, trong sai số công bố của phương pháp. Một đoạn có nhãn mâu thuẫn tại cùng timestamp được báo ambiguous, không chọn tùy ý.

“Tossing count” cần quy đổi x/y/z, sample rate, ngưỡng và cách gộp sự kiện; chưa đặt giá trị từ dao động raw. Các mức Normal/Good/Warning và điểm tổng chỉ có khi ngưỡng/công thức được định nghĩa; không tự áp từ ảnh mẫu.

## 7. Điều kiện âm thanh và so sánh theo ngày

Lưu condition `SOUND/NO_SOUND/UNKNOWN`, danh sách track do người dùng khai báo, phiên bản nội dung, thời lượng dự kiến/thực tế nếu biết, thứ tự và khoảng phát. Không khẳng định âm thanh đã thực sự phát chỉ từ ảnh chọn bài.

Biểu đồ theo ngày nhóm theo participant + loại phiên + metric code + unit + phương pháp tương thích. Ngày nhiều phiên hiển thị từng phiên; tổng thời lượng chỉ gộp các đoạn không chồng nhau, score không lấy trung bình tùy ý. Nếu cần mean trên phiên, phải nêu là trung bình phiên và số phiên, không coi là điểm ngày.

So sánh SOUND/NO_SOUND trong bản đầu là mô tả, kèm số phiên, độ bao phủ và điều kiện khác biệt; không kết luận âm thanh gây cải thiện chỉ từ chênh lệch một vài đêm. Ảnh/điểm ứng dụng lưu riêng như `reference_observations`, có nguồn và mức xác nhận; không trộn vào metric website sinh ra.

## 8. Khả năng tái lập và kiểm chứng

Mỗi lần chạy lưu: input file/hash, metadata revision, schema version, label mapping version hoặc null, pipeline version, code revision/container digest, cấu hình đầy đủ, các version thư viện liên quan, seed nếu có yếu tố ngẫu nhiên, thời điểm, số mẫu và exclusions. Cùng input/cấu hình sinh cùng chỉ số trong tolerance đã công bố.

Bộ kiểm thử khi triển khai gồm: mẫu ngắn tính tay được, toàn nhãn unknown, timeline trùng, qua đêm/reset, NaN/Infinity, khoảng thiếu, nhiều phiên trùng giờ, CSV lỗi và worker retry. Đối chiếu trực tiếp với ảnh chỉ sau khi xác nhận cùng phiên/thuật toán/định nghĩa thời lượng; ảnh ứng dụng không tự là chuẩn chuyên môn.

Trước khi gọi kết quả chuyên biệt là “đã kiểm chứng”, cần người phụ trách xác nhận tài liệu thiết bị, tiêu chí và bộ dữ liệu chuẩn. Tài liệu hiện tại đã thiết kế đường xử lý nhưng chưa triển khai bộ phân tích Focus/Sleep.
