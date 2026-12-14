# Kế hoạch thực hiện website thử nghiệm Focus và Sleep

Mục tiêu của bản đầu là để người tham gia tự nộp dữ liệu hằng ngày hoặc quản trị viên nộp thay, sau đó xem kết quả kiểm tra và thống kê tự động cho từng phiên. Quản trị viên có thể duyệt kết quả, so sánh nhiều ngày và xuất báo cáo.

**Mốc lập kế hoạch ngày 14/12/2026.** Dự kiến 12 tuần cho nhóm 2 người, tính từ tuần bắt đầu thực hiện. Đây là ước tính để phân việc khi chưa có hạn nộp và số giờ làm việc mỗi tuần. Cuối tuần 2, dùng thời gian thực tế của hai tuần đầu để điều chỉnh lịch. Nếu làm cá nhân, thực hiện lần lượt hai phần việc trong từng Phase và giữ nguyên tiêu chí nghiệm thu.

| Mốc | Sản phẩm cần trình diễn |
| --- | --- |
| Cuối tuần 2 | Bản mẫu giao diện đi được từ chọn người đến kết quả, kèm dữ liệu kiểm thử tính tay |
| Cuối tuần 6 | Tải CSV lớn, ngắt mạng, tiếp tục, lưu bản gốc và kiểm tra được tệp đã nhận |
| Cuối tuần 8 | **Bản dùng thử cốt lõi** tự kiểm tra, phân tích mô tả và hiển thị cả hai phiên mẫu theo ngày |
| Cuối tuần 10 | Quản trị viên duyệt, chọn kết quả, so sánh nhiều ngày và xuất CSV, XLSX, PDF |
| Cuối tuần 12 | Bản thử nghiệm có thể cài lại, kèm bằng chứng kiểm thử, phục hồi và nghiệm thu người dùng |

Các mã TK trỏ tới [danh mục thiết kế bắt buộc](08-DESIGN-CHECKLIST.md). Các mã KT trỏ tới [kịch bản và kết quả kiểm thử mong đợi](09-TEST-PLAN.md). Chỉ đánh dấu hoàn thành khi có sản phẩm và bằng chứng tương ứng.

## Phân công và điểm xuất phát

**Bổ sung ngày 14/12/2026.** [Đối chiếu ba nguồn UTT](11-UTT-SURVEYS.md) bổ sung bảng hỏi nền, phiếu trước và sau, CSV SART và thiết kế ghép theo người–đêm–phiên. Mục 4 của tài liệu phân việc cho Phase 3–6. DDL và OpenAPI Phase 2 hiện có chưa bao gồm các bổ sung này.

| Phần việc | Người phụ trách đề xuất | Trách nhiệm |
| --- | --- | --- |
| A | Giao diện và nghiệp vụ | Luồng người dùng, React, tích hợp API, kiểm thử trình duyệt, hướng dẫn sử dụng |
| B | Dữ liệu và xử lý nền | FastAPI, PostgreSQL, kho tệp, xử lý CSV, kiểm thử tích hợp và vận hành |
| Cả hai | Thiết kế và nghiệm thu | Thống nhất hợp đồng dữ liệu, kiểm tra chéo kết quả, ghi nhận lỗi và trình diễn cuối mỗi Phase |

Đã có [khảo sát mẫu](00-SAMPLE-DATA.md), [SRS](01-SRS.md), [15 ca sử dụng](02-USE-CASES.md), [ERD logic](03-DATABASE.md), [kiến trúc](04-ARCHITECTURE.md), [danh sách API](05-REST-API.md), [quy tắc phân tích](06-ANALYSIS.md) và [công cụ khảo sát CSV](../tools/profile_trial_csv.py). [Phase 2](10-PHASE-2.md) bổ sung bản mẫu giao diện, cấu trúc dữ liệu vật lý và OpenAPI. Ứng dụng thật và kiểm thử hệ thống thuộc các Phase tiếp theo.

## Phase 1 · Tuần 1 · Chốt dữ liệu và phạm vi

- [ ] A mô tả một ngày thực tế của người tự nộp và một ngày của quản trị viên nộp thay. Xác định trường bắt buộc, cách sửa nhầm người, lịch yêu cầu và người được phép duyệt.
- [ ] B đối chiếu hai tệp mẫu với kết quả khảo sát đã lưu. Lập từ điển cột, bộ CSV nhỏ có đáp án, dữ liệu lỗi và danh sách thông tin cần hỏi đơn vị cung cấp thiết bị.
- [ ] Cả nhóm chốt cách gán ngày cho phiên qua đêm, phân biệt ngày đo với ngày tải lên và ngày trên ảnh. Đánh dấu chỉ số nào tính được, chỉ số nào cần thêm bằng chứng.

**Đầu ra** gồm TK-01 và TK-02. **Qua Phase khi** KT-01 và KT-02 đạt, người phụ trách giải thích được cách xử lý phiên Sleep tối 29 đến sáng 30 và lý do điểm chưa xác định phải để trống.

## Phase 2 · Tuần 2 · Thiết kế trước khi lập trình

- [x] A dựng [sơ đồ điều hướng và bản mẫu](10-PHASE-2.md). Đã [thử kỹ thuật](phase-2/verification.md) trên hai kích thước màn hình, gồm chọn người, nộp, sửa lỗi, xem thống kê và nhận biết bản chưa duyệt.
- [x] B hoàn thiện trình tự tải và xử lý nền, [bảng vật lý và khóa chống trùng](phase-2/schema.sql), [OpenAPI](phase-2/openapi.yaml) và [phản hồi mẫu](phase-2/examples.json).
- [x] Đã chuẩn bị mẫu báo cáo, ma trận quyền, trạng thái trống, lỗi, phục hồi, giới hạn dung lượng và mục tiêu đo tải đề xuất.
- [ ] Đại diện người dùng tự thử các luồng và cả nhóm xác nhận thiết kế, mẫu báo cáo, quyền và thông số đề xuất.

**Đầu ra** gồm bản thiết kế TK-03 đến TK-10. **Qua Phase khi** KT-03 và KT-04 đạt trên bản mẫu và đặc tả. Mọi màn hình đã có nguồn dữ liệu, quyền, hành động và phản hồi khi thất bại.

## Phase 3 · Tuần 3 và 4 · Tài khoản, nghiên cứu và phiên đo

Đã triển khai [bản chạy Docker và kiểm thử](12-PHASE-3.md) cho tài khoản, ghi danh, vòng đời nghiên cứu, lịch, phiên đo và khảo sát. Đã kiểm tra hai đường tạo phiên bằng P01 và quản trị viên. Phần nộp tệp của KT-09 được kiểm thử trong Phase 4.

| Tuần | A thực hiện | B thực hiện |
| --- | --- | --- |
| 3 | Đăng nhập, đổi mật khẩu, chọn nghiên cứu và người tham gia theo quyền | Khởi tạo môi trường, migration, dữ liệu thử, phiên đăng nhập, tài khoản và ghi danh |
| 4 | Lịch ngày, tạo Focus hoặc Sleep, xác nhận người được đo, giờ và điều kiện âm thanh | Vòng đời nghiên cứu, lịch kỳ vọng, phiên đo, phiên bản thông tin và nhật ký thao tác |

**Phụ thuộc** vào ma trận quyền và hợp đồng đã duyệt ở Phase 2. Khởi tạo sẵn cấu hình mô tả cơ bản cho từng loại phiên để có thể mở nghiên cứu thử.

**Qua Phase khi** KT-05 đến KT-10 đạt. Trình diễn hai đường nộp dữ liệu cho cùng một người, một người chưa có tài khoản và trường hợp tài khoản vừa bị khóa. Đối chiếu trực tiếp qua API và giao diện.

## Phase 4 · Tuần 5 và 6 · Tải và lưu dữ liệu lớn

Đã triển khai [tải từng phần, xác minh nền và quản lý phiên bản](13-PHASE-4.md). Bản cục bộ dùng volume Docker riêng. Đã thử gián đoạn và tải tiếp bằng tệp Sleep mẫu trên Chrome. Yêu cầu QC chờ Phase 5 xử lý.

| Tuần | A thực hiện | B thực hiện |
| --- | --- | --- |
| 5 | Chọn CSV và ảnh, hiển thị tiến độ theo byte, hủy và tiếp tục sau mất mạng | Kho tệp riêng tư, tải từng phần, đối chiếu phần đã nhận, giới hạn tệp và quyền hoàn tất |
| 6 | Xem danh sách các bản CSV, chọn bản thay thế, theo dõi xác minh và xử lý lỗi | Xác minh SHA-256, chống tạo bản trùng, tạo tác vụ kiểm tra bền vững, phục hồi khi mất phản hồi |

**Phụ thuộc** vào phiên đo và phân quyền ở Phase 3. **Qua Phase khi** KT-11 đến KT-17 đạt. Tệp Sleep mẫu được tải tiếp sau gián đoạn, có đúng nội dung gốc, mỗi lần hoàn tất hợp lệ chỉ tạo một yêu cầu kiểm tra. Phần kiểm tra nội dung CSV được hoàn thiện ở Phase 5.

## Phase 5 · Tuần 7 và 8 · Check data và Analyze data

Đã triển khai [kiểm tra và phân tích theo phiên](14-PHASE-5.md). Đã đối chiếu [số liệu Focus, Sleep và hiệu năng](evidence/phase-5-benchmark.json). SART2 và phiếu tự chấm hiển thị riêng. Chưa có quy ước chuyển mã thô sang nhãn chuyên môn hoặc công thức chấm điểm Focus và Sleep.

| Tuần | A thực hiện | B thực hiện |
| --- | --- | --- |
| 7 | Hiển thị lỗi theo dòng và cột, cách sửa, trạng thái kiểm tra và các chỉ số có thể tính | Đọc CSV từng phần, kiểm tra cấu trúc, số, thời gian, mã và quy tắc cho phép phân tích |
| 8 | Trang kết quả, đồ thị hai kênh, phân bố mã, lịch sử ngày và trạng thái chưa duyệt | Tự chạy thống kê, tạo dữ liệu đồ thị rút gọn, lưu nguồn kết quả, xử lý tác vụ bị gián đoạn |

**Qua Phase khi** KT-18 đến KT-26 đạt. Đóng trình duyệt sau khi tải xong, mở lại vẫn thấy kết quả. Chạy hai tệp mẫu cho đúng số dòng và phân bố mã, kiểm tra các phép tính bằng bộ số nhỏ độc lập. Phiên bị chặn có nguyên nhân và đường sửa rõ ràng.

**Đây là mốc ưu tiên nếu thời gian hạn chế.** Có thể trình diễn luồng thu thập và phân tích mô tả tại đây. Phần báo cáo đã duyệt và nghiệm thu vận hành vẫn thuộc hai Phase sau.

## Phase 6 · Tuần 9 và 10 · Duyệt, so sánh và báo cáo

| Tuần | A thực hiện | B thực hiện |
| --- | --- | --- |
| 9 | Màn hình đối chiếu phiên bản, chấp nhận hoặc từ chối, chọn kết quả, cấu hình phương pháp | Lưu lịch sử duyệt, kiểm tra phiên bản đồng thời, chạy với cấu hình mới, cách ly phiên gán sai |
| 10 | So sánh nhiều ngày, lọc theo loại phiên và âm thanh, xuất và xem trạng thái báo cáo | Tổng hợp kết quả hợp lệ, tạo CSV/XLSX/PDF theo danh sách lần chạy, kiểm tra quyền tải lại |

**Qua Phase khi** KT-27 đến KT-33 đạt. Thay CSV hoặc sửa giờ sau duyệt làm kết quả cũ rời báo cáo hiện hành. Có thể truy lại bản cũ và đối chiếu số liệu giữa giao diện và cả ba định dạng xuất.

**Đã triển khai ngày 15/12/2026.** [Hướng dẫn và kiểm thử Phase 6](15-PHASE-6.md) mô tả phạm vi so sánh, quy tắc duyệt, quyền xuất và các giới hạn của dữ liệu nguồn.

## Phase 7 · Tuần 11 và 12 · Kiểm thử hệ thống và bàn giao

| Tuần | A thực hiện | B thực hiện |
| --- | --- | --- |
| 11 | Chạy luồng của hai vai trò, kiểm tra điện thoại, bàn phím, thông báo lỗi và sửa lỗi giao diện | Đo tải API, bộ nhớ khi xử lý Sleep, thử ngắt tiến trình, phục hồi kho tệp và cơ sở dữ liệu |
| 12 | Tổ chức dùng thử với người tham gia và quản trị viên, ghi kết quả, hoàn thiện hướng dẫn và kịch bản demo | Cài mới từ tài liệu, kiểm tra cấu hình, sao lưu, khôi phục và quay về phiên bản trước |

**Cập nhật 15/12/2026.** Đã triển khai [PulseLab 0.7.1](16-PHASE-7.md). Còn thử trên điện thoại thật và [nghiệm thu hai vai trò](phase-7/NGHIEM-THU.md).

**Qua Phase khi** KT-34 đến KT-40 đạt và các lỗi đã sửa được kiểm tra lại theo [điều kiện phát hành](09-TEST-PLAN.md#dieu-kien-phat-hanh). Bàn giao mã nguồn, migration, cấu hình mẫu không chứa bí mật, OpenAPI, hướng dẫn cài đặt và sử dụng, dữ liệu giả lập, biên bản kiểm thử, báo cáo mẫu và danh sách giới hạn còn lại.

## Nhánh phụ thuộc thông tin thiết bị

Từ tuần 1, đề nghị đơn vị thử nghiệm xác nhận đơn vị đo, tần số lấy mẫu, ý nghĩa thời gian theo gói hoặc mẫu, bảng mã `sensor`, `focus`, `stage`, mã thiếu và công thức tính điểm. Kiểm tra lại tình trạng ở tuần 7 trước khi chọn chỉ số hiển thị.

| Thông tin đã có | Phạm vi có thể nghiệm thu |
| --- | --- |
| Chỉ có hai CSV và ảnh tham chiếu | Kiểm tra kỹ thuật, số dòng, phân bố mã, thống kê kênh và đồ thị theo thứ tự mẫu |
| Có quy ước nhãn và trục thời gian đáng tin cậy | Thử tính thời lượng từng trạng thái, tách khoảng thiếu và nhãn chưa biết, đối soát tổng thời gian |
| Có thêm phương pháp tính điểm và bộ kết quả chuẩn | Chạy xác minh riêng từng chỉ số, công bố phiên bản phương pháp sau khi đạt sai số đã thống nhất |

Chưa có đủ bằng chứng thì giữ `NOT_COMPUTABLE` và lý do trên màn hình lẫn báo cáo. Kế hoạch 12 tuần bao gồm phân tích mô tả. Thời gian kiểm chứng thuật toán chuyên biệt được ước lượng khi có tài liệu và bộ chuẩn. Việc so sánh, duyệt và xuất các chỉ số mô tả vẫn tiếp tục theo lịch.
