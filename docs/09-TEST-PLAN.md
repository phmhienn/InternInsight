# Kế hoạch kiểm thử và nghiệm thu website Focus và Sleep

Tài liệu gồm **40 ca kiểm thử dự kiến** theo [7 Phase](07-IMPLEMENTATION-PLAN.md). Cột cuối là kết quả mong đợi. Các ca kiểm thử website chưa được chạy. Mỗi ca có thể cần nhiều lượt chạy theo vai trò, loại tệp hoặc trường hợp lỗi.

## Cách tổ chức

| Khi nào | Cách kiểm tra | Bằng chứng cần lưu |
| --- | --- | --- |
| Khi duyệt yêu cầu và bản mẫu | Đi thử từng vai trò, kiểm tra biểu mẫu, sơ đồ và hợp đồng API | Ghi chú quyết định, bản mẫu đã sửa, ví dụ yêu cầu và phản hồi |
| Mỗi lần thay đổi mã nguồn | Tự động kiểm tra quy tắc ngày, số học, quyền và chuyển trạng thái. Kiểm thử tích hợp với PostgreSQL và kho tệp thử nghiệm cho thay đổi liên quan | Phiên bản mã, báo cáo kiểm thử, đầu vào và sai lệch nếu có |
| Cuối mỗi Phase | Chạy các ca của Phase và kiểm tra lại luồng cũ có liên quan | Mã phiên, mã lần chạy, ảnh hoặc phản hồi API đã che thông tin riêng |
| Trước bàn giao | Chạy lại toàn bộ ca áp dụng, thử tải, phục hồi, kiểm thử từ đầu đến cuối và nghiệm thu với người dùng | Báo cáo đo, biên bản dùng thử, danh sách lỗi và kết quả kiểm tra lại |

## Chuẩn bị dữ liệu

- **Quyền truy cập.** Dùng một nghiên cứu đang mở, một nghiên cứu đã đóng, một quản trị viên, hai tài khoản người tham gia P01 và P02, cùng P03 chưa có tài khoản. Nhân viên NV1 được nộp thay P01 và P03. NV2 được duyệt và xuất cho P01. Thay đổi từng quyền riêng lẻ theo ca thử.
- **Lịch và phiên.** Tạo ngày không có kế hoạch, ngày yêu cầu một Focus và một Sleep, ngày có hai Focus chồng giờ. Dùng thêm hai ngày giả lập có cùng phương pháp và một ngày dùng phương pháp khác để thử so sánh.
- **Tệp đã khảo sát.** Dùng hai CSV và bốn ảnh mô tả trong [khảo sát mẫu](00-SAMPLE-DATA.md). So với [bằng chứng đã lưu](evidence/sample-profile.json) theo SHA-256. Dùng môi trường được phép truy cập dữ liệu mẫu. Dùng tệp giả lập cho kiểm thử tự động thông thường.
- **Tệp lỗi.** Thay từng yếu tố riêng trên bản sao mẫu nhỏ. Chuẩn bị tệp rỗng, chỉ có tiêu đề, sai cấu trúc, ký tự lỗi, ô trống, số không hữu hạn, sai giờ, tệp lớn vượt giới hạn và ảnh hỏng.

### Mẫu tính tay cho KT-20 và KT-22

Dùng [tệp Sleep UTF-8 bốn dòng](phase-2/sleep-4.csv) và [bản thiếu ch2](phase-2/sleep-missing-ch2.csv). Xác nhận hai mốc thời gian thuộc hai ngày liên tiếp trong cùng múi giờ. Chỉ dùng mẫu này để kiểm tra thuật toán số học và thứ tự thời gian. Xem [biên bản KT-03 và KT-04](phase-2/verification.md) để phân biệt kết quả thử bản mẫu và các ca chưa chạy.

```csv
time,ch1,ch2,sensor,x,y,z,battery,stage
23:59:59.999,-3,0,1,1,2,3,90,-1
23:59:59.999,3,0,1,1,2,3,90,0
00:00:00.001,-3,4,1,1,2,3,90,1
00:00:00.001,3,4,1,1,2,3,90,1
```

| Kênh | Số mẫu | Min | Max | Trung bình | Độ lệch chuẩn tổng thể | RMS |
| --- | --- | --- | --- | --- | --- | --- |
| ch1 | 4 | −3 | 3 | 0 | 3 | 3 |
| ch2 | 4 | 0 | 4 | 2 | 2 | √8 ≈ 2,828427125 |

Tệp có 2 cặp thời gian liền nhau bằng nhau, 1 lần qua nửa đêm và khoảng cách đầu–cuối 2 ms. Các mã −1, 0 và 1 xuất hiện lần lượt 1, 1 và 2 lần. So số đếm chính xác. Với mẫu nhỏ này, đề xuất sai số tuyệt đối tối đa 0,000001 cho số thực trước làm tròn giao diện. Hai mili giây là khoảng giữa hai mốc đồng hồ. Không suy thời lượng ngủ từ mẫu này.

## Phase 1 và 2 · Kiểm tra thiết kế

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-01 | Tuần 1. Đối chiếu tên tệp, SHA-256, cột và số dòng với bằng chứng mẫu | Nhận đúng hai cấu trúc. Nếu hash khác thì ghi nhận bộ dữ liệu mới trước khi dùng đáp án cũ |
| KT-02 | Tuần 1. Đi qua ví dụ Sleep 29–30/10, ngày tải muộn và ảnh ứng dụng. Rà từng chỉ số với từ điển dữ liệu | Tách ngày đo, ngày ảnh và ngày nộp. Chỉ rõ dữ liệu nào còn thiếu để tính thời lượng hoặc điểm |
| KT-03 | Tuần 2. Thử bản mẫu với P01, NV1 và quản trị viên trên hai cỡ màn hình | Mỗi vai trò tìm được tác vụ của mình. Trước khi gửi thấy rõ người được đo, ngày và loại. Lỗi có hành động khắc phục |
| KT-04 | Tuần 2. Đối chiếu [10 hạng mục thiết kế](08-DESIGN-CHECKLIST.md), SRS, ERD và ví dụ API cho đường thành công, gửi lặp, thiếu quyền và dữ liệu lỗi | Mỗi yêu cầu có ca sử dụng, dữ liệu lưu, quyền, phản hồi và ca kiểm thử. Không có trạng thái giao diện thiếu đường xử lý |

## Phase 3 · Tài khoản và phiên đo

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-05 | Đăng nhập sai, dùng mật khẩu tạm, đổi mật khẩu, đăng xuất rồi thử dùng lại phiên cũ | Từ chối đăng nhập sai theo cấu hình. Mật khẩu tạm chỉ cho phép thao tác tối thiểu. Phiên cũ mất hiệu lực sau khi đổi hoặc đăng xuất |
| KT-06 | Tạo trùng mã người tham gia hoặc ghi danh hai lần trong một nghiên cứu. NV1 tạo phiên cho P03 | Từ chối bản trùng. Phiên thuộc P03, người thao tác là NV1 dù P03 không có tài khoản |
| KT-07 | P01 sửa ID sang P02. NV1 thử đọc người ngoài phân công và thử duyệt khi chỉ được nộp | Tài nguyên ngoài phạm vi trả 404. Hành động vượt quyền trên tài nguyên nhìn thấy trả 403. Danh sách và số đếm không lộ dữ liệu khác |
| KT-08 | Thử tạo phiên ở DRAFT, RUNNING và CLOSED. Thử đổi trạng thái bằng sửa trực tiếp. Admin mở lại có lý do | Chỉ RUNNING nhận phiên mới. Đóng đợt giữ lịch sử, chặn ghi mới. Mở lại có lưu người, thời điểm và lý do |
| KT-09 | Tạo hai Focus cùng ngày và Sleep qua đêm, tải vào ngày hôm sau. Thử giờ kết thúc trước giờ bắt đầu và hai người sửa cùng phiên | Lưu riêng từng phiên, mặc định gán Sleep vào ngày bắt đầu. Báo giờ sai. Lần lưu có phiên bản cũ trả 409 và không ghi đè |
| KT-10 | Thu hồi phân công NV1 khi đang đăng nhập rồi mở lại phiên cũ, danh sách và lịch | Mất quyền trên lần truy cập kế tiếp. Nhật ký giữ người từng thao tác, quản trị viên tra được sự kiện thu hồi |

## Phase 4 · Tải tệp và lưu trữ

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-11 | Tải Sleep mẫu, ngắt mạng sau khi đã nhận vài phần, tải lại trang, chọn lại đúng tệp rồi tiếp tục | Máy chủ đối chiếu phần đã nhận, chỉ gửi phần thiếu. Đủ 438.779.187 byte và khớp SHA-256 |
| KT-12 | Gửi hoàn tất hai lần hoặc đồng thời với cùng khóa. Dùng lại khóa đó với nội dung khác | Một bản dữ liệu và một yêu cầu QC cho lần hoàn tất. Nội dung khác với cùng khóa trả 409 |
| KT-13 | Chọn lại tệp cùng tên khác nội dung, thử thiếu một phần, sai kích thước và sai SHA-256 dự kiến | Chặn ghép sai phần. Tệp không toàn vẹn không chuyển sang AVAILABLE, không dùng để phân tích. Báo cách nộp lại |
| KT-14 | Tải ảnh PNG/JPG hợp lệ, ảnh hỏng, tệp đổi đuôi giả ảnh và thử gắn ảnh của phiên khác | Chỉ ảnh đã xác minh thuộc đúng phiên được liên kết. Giá trị trên ảnh nằm ở phần tham chiếu, không ghi vào chỉ số tính toán |
| KT-15 | Thử CSV và ảnh tại giới hạn cấu hình rồi vượt 1 byte. Thử URL phần tải đã hết hạn và thu hồi quyền trước khi hoàn tất | Chấp nhận kích thước đúng giới hạn nếu đủ điều kiện. Tệp quá lớn trả 413. Chỉ cấp lại URL khi còn quyền, chặn hoàn tất sau thu hồi |
| KT-16 | Nộp cùng nội dung qua hai lượt tải riêng trong một phiên, sau đó thử cùng nội dung ở người khác | Trong cùng phiên chỉ có một bản gốc được dùng. Bản trùng trỏ về bản gốc, không nhân kết quả. Không liên kết hay tiết lộ dữ liệu giữa hai người |
| KT-17 | Ngắt API sau khi kho đã ghép tệp nhưng trước khi ghi xong cơ sở dữ liệu. Khởi động lại và kiểm tra lượt tải dở | Đối soát được trạng thái COMPLETING, không tạo thêm tệp hoặc tác vụ. Lượt bỏ dở hết hạn được dọn mà không xóa bản hợp lệ |

## Phase 5 · Chất lượng dữ liệu và tính đúng của phân tích

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-18 | Thử CSV rỗng, chỉ có tiêu đề, thiếu hoặc trùng cột, sai số trường, sai mã hóa, dùng cột stage cho Focus. Thử thêm tệp UTF-8 có BOM hợp lệ | Lỗi cấu trúc trả QC BLOCKED kèm nguyên nhân và dòng hoặc cột khi xác định được. Không chạy phân tích trên tệp bị chặn. Tệp BOM hợp lệ đọc đúng |
| KT-19 | Chèn ô trống, chữ, NaN và Infinity vào từng cột. Thử cột không còn mẫu hữu hạn | Đếm lỗi riêng theo cột. Theo chính sách đã chọn, chỉ số bị ảnh hưởng có lý do thiếu hoặc nêu rõ số mẫu loại. Không thay số lỗi bằng 0, không chia cho 0 |
| KT-20 | Chạy mẫu bốn dòng, thử bước lùi nhỏ, giờ sai, đặt lại đồng hồ và thiếu ngày xác nhận | Mẫu chuẩn giữ đủ 4 dòng và khoảng 2 ms. Không tự xóa dòng trùng thời gian, không tự coi mọi bước lùi là sang ngày. Thời gian mơ hồ được gắn cờ |
| KT-21 | Chạy lại hai tệp gốc sau khi khớp hash. Đối chiếu toàn bộ số đếm và phân bố mã với JSON | Focus có 156.825 dòng và 113.627 cặp thời gian bằng nhau. Sleep có 6.319.250 dòng, 4.447.410 cặp bằng nhau và 1 ứng viên qua đêm. Tổng số từng mã khớp số dòng |
| KT-22 | Tính min, max, trung bình, độ lệch chuẩn tổng thể và RMS trên mẫu bốn dòng. Đổi kích thước phần đọc lần lượt thành 1, 3 và 4 dòng | Mọi kết quả khớp bảng tính tay trong sai số đã nêu, kể cả trung bình ch1 bằng 0. Kết quả không đổi khi ranh giới phần đọc thay đổi |
| KT-23 | Chạy cấu hình cơ bản khi chưa biết bảng mã, tần số hoặc công thức. So với ảnh tham chiếu có điểm | Vẫn có số mô tả và phân bố mã. Điểm hoặc thời lượng thiếu căn cứ trả `NOT_COMPUTABLE`, giá trị `null` và lý do. Không sao chép điểm từ ảnh |
| KT-24 | Đóng trình duyệt sau khi nộp. Dừng tiến trình nền khi đang chạy, thử lại sau khi hết quyền giữ tác vụ, rồi cho tiến trình cũ ghi kết quả. Thử hủy riêng một tác vụ khác | Xử lý tiếp khi mở lại. Chỉ lần xử lý còn hiệu lực được ghi kết quả. Tác vụ đã hủy không công bố kết quả muộn. Lỗi dữ liệu không bị thử lại vô hạn |
| KT-25 | Xem đồ thị ch1 và ch2 trên tệp lớn, phóng to một vùng và đối chiếu cực trị với dữ liệu gốc | Tối đa 5.000 nhóm điểm mỗi kênh. Khi chưa rõ trục thời gian, dùng thứ tự mẫu. Cực trị hiển thị đúng vùng và số thống kê không phụ thuộc mức phóng to |
| KT-26 | So lịch không có kế hoạch, ngày yêu cầu hai phiên, một phiên nộp hai bản CSV, bản QC bị chặn nhưng tệp toàn vẹn và phiên lưu trữ | Đếm mỗi phiên có bản đang chọn AVAILABLE một lần. Lỗi QC hiển thị riêng. Loại phiên lưu trữ và cách ly. Ngày không có lịch không bị kết luận thiếu |

## Phase 6 · Duyệt, lịch sử và báo cáo

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-27 | NV2 chấp nhận rồi chọn kết quả. Thử hai người chọn cùng phiên bản. Sau đó ghi quyết định từ chối có lý do | Chỉ bản hợp lệ được chọn. Thao tác xung đột trả 409. Từ chối mới loại kết quả khỏi báo cáo hiện hành và giữ lịch sử quyết định |
| KT-28 | Nộp CSV thay thế, kiểm tra trước và sau khi chọn. Sửa giờ sau duyệt, dùng lại QC cũ rồi yêu cầu phân tích hai lần với đầu vào mới | Tải bản mới chưa tự thay bản đang dùng. Khi đổi đầu vào, kết quả cũ chỉ còn trong lịch sử. QC khác phiên bản bị từ chối. Không tạo hai lần phân tích giống nhau |
| KT-29 | So nhiều ngày có số 0, giá trị thiếu, hai phiên chồng giờ, điều kiện âm thanh khác nhau, khác đơn vị hoặc phương pháp | Hiện từng phiên và số mẫu, tách số 0 khỏi giá trị thiếu. Không cộng trùng giờ, không trộn Focus với Sleep hoặc gộp phương pháp không tương thích |
| KT-30 | Xuất CSV, XLSX, PDF cho cùng các lần chạy. Thử đủ chế độ xem trước, đã chọn và lịch sử. Dùng ghi chú tiếng Việt có dấu phẩy, xuống dòng và chuỗi bắt đầu bằng dấu bằng | Đúng số liệu, đơn vị, mã nguồn kết quả, lý do thiếu và nhãn duyệt. PDF đọc rõ tiếng Việt. Dữ liệu văn bản không thực thi như công thức trong bảng tính |
| KT-31 | Cho NV2 quyền xuất thêm một người, yêu cầu báo cáo hai người rồi thu hồi một quyền khi chờ và sau khi tạo tệp. Thử tải bằng ID trực tiếp | Từ chối toàn bộ yêu cầu hoặc lượt tải khi thiếu quyền trên bất kỳ đầu vào nào. Ghi sự kiện cần truy vết, không trả báo cáo một phần |
| KT-32 | Admin cách ly phiên gán sai khi có tác vụ chờ và báo cáo đã tạo. Mở lại bằng người tham gia và nhân viên | Phiên biến mất khỏi lịch, biểu đồ, ảnh, tệp gốc và báo cáo liên quan. Tác vụ bị hủy không ghi muộn. Admin truy được lý do và lịch sử |
| KT-33 | Công bố cấu hình mới cho Focus trong lúc một tác vụ đang chạy. Sửa trực tiếp bản đã công bố, chọn nhầm cấu hình Sleep, thử chạy lại theo bản mới | Từ chối sửa bản đã công bố và dùng sai loại. Tác vụ cũ giữ nguyên phương pháp, bản mới tạo kết quả riêng. Không bật điểm khi chưa có phương pháp đã xác nhận |

## Phase 7 · Toàn hệ thống và nghiệm thu

| Mã | Thao tác | Kết quả mong đợi |
| --- | --- | --- |
| KT-34 | P01 tự nộp Focus. NV1 nộp Sleep qua đêm thay P01. Sau xử lý, NV2 duyệt, chọn và xuất báo cáo | Một ngày thử nghiệm có hai phiên riêng. Đúng người được đo, người nộp, thời gian, trạng thái và nội dung xuất. P02 không xem được |
| KT-35 | Thử trên điện thoại và máy tính. Chỉ dùng bàn phím để tạo phiên, nộp tệp, sửa lỗi và đọc kết quả. Kiểm tra trên ít nhất hai trình duyệt mục tiêu | Không mất nút chính, nhãn, dấu tiếng Việt hay thông tin người nhận. Nhìn thấy vị trí lấy nét. Hiểu lỗi và đọc số liệu mà không cần phân biệt màu |
| KT-36 | Trên môi trường thử, cho 20 người dùng đồng thời xem lịch, danh sách và chi tiết phiên. Làm nóng 1 phút rồi đo 5 phút. Lặp lại khi đang xử lý Sleep | Báo p95 và tỷ lệ lỗi riêng cho từng API và từng lượt đo. Mục tiêu đề xuất p95 dưới 1 giây cho từng API thông tin phiên, không có lỗi máy chủ chưa giải thích |
| KT-37 | Chạy riêng tệp Sleep mẫu qua kiểm tra, phân tích và tạo dữ liệu đồ thị ba lượt độc lập trong môi trường thử | Mỗi lượt đọc đủ 6.319.250 dòng, không hết bộ nhớ, số liệu khớp nhau. Ghi thời gian từng bước, RAM đỉnh và dung lượng phản hồi. Mục tiêu đề xuất dưới 1 GiB RAM mỗi tác vụ |
| KT-38 | Cài mới, tạo phiên, sao lưu cả cơ sở dữ liệu và kho tệp cùng mốc. Khôi phục sang môi trường trống, thử quay về phiên bản ứng dụng trước theo hướng dẫn | Tệp khớp hash, phiên mở được, liên kết kết quả và quyền còn đúng. Ghi thời gian khôi phục và mọi bước cần can thiệp |
| KT-39 | Kiểm tra yêu cầu thay đổi thiếu mã chống giả mạo, truy cập tệp ngoài quyền, nhật ký lỗi và cấu hình môi trường | Từ chối thao tác trái phép, kho tệp không công khai. Nhật ký không lộ mật khẩu, mã phiên đăng nhập hay nội dung CSV. Truy được người thực hiện và thời điểm |
| KT-40 | Người đại diện từng vai trò tự làm kịch bản nghiệm thu bên dưới. Ghi bước cần trợ giúp, lỗi, quyết định và chạy lại sau sửa | Ba vai trò hoàn thành nhiệm vụ, giải thích được trạng thái và kết quả, có biên bản nghiệm thu cùng danh sách giới hạn |

Hai mục tiêu KT-36 và KT-37 lấy từ [SRS](01-SRS.md). Ghi cấu hình máy, phiên bản phần mềm, quy mô dữ liệu, cách đo RAM và số yêu cầu trong mỗi lượt. Với KT-37, bảo đảm mỗi lượt thực sự xử lý tệp bằng cách khởi tạo môi trường thử độc lập. Thời gian xử lý và khôi phục được đo để lập mốc đối chiếu, hiện chưa có hạn cam kết.

## Đối chiếu phạm vi

| Yêu cầu | Ca sử dụng | Ca thử trọng tâm |
| --- | --- | --- |
| FR-01, FR-02 | UC-01, UC-02 | KT-05, KT-06, KT-07, KT-10, KT-39 |
| FR-03, FR-16 | UC-03, UC-04 | KT-02, KT-08, KT-09, KT-26 |
| FR-04, FR-05, FR-08 | UC-05, UC-06 | KT-11, KT-12, KT-13, KT-14, KT-15, KT-16, KT-17, KT-28 |
| FR-06, FR-07, FR-15 | UC-07, UC-08, UC-14 | KT-01, KT-18, KT-19, KT-20, KT-21, KT-22, KT-23, KT-24, KT-33 |
| FR-09, FR-10, FR-12 | UC-09, UC-10 | KT-25, KT-26, KT-29, KT-34 |
| FR-11, FR-13 | UC-11, UC-12 | KT-27, KT-28, KT-30, KT-31, KT-33 |
| FR-14, FR-17 | UC-13, UC-15 | KT-10, KT-31, KT-32, KT-39 |
| Thiết kế và vận hành chung | Toàn bộ hệ thống | KT-03, KT-04, KT-35, KT-36, KT-37, KT-38, KT-40 |

## Nghiệm thu với người dùng

1. **Người tham gia** tự chọn ngày, tải Focus, đọc cảnh báo và phân biệt số 0 với chỉ số chưa tính được. Đóng trình duyệt rồi tìm lại phiên.
2. **Nhân viên** chọn đúng người, nộp Sleep qua đêm, tiếp tục khi mất mạng và xử lý một tệp lỗi. Dùng tài khoản có quyền duyệt để chọn kết quả, so sánh hai ngày và xuất báo cáo.
3. **Quản trị viên** thiết lập nghiên cứu, giao quyền, đặt lịch, thu hồi quyền và cách ly một phiên thử gán sai. Kiểm tra lại lịch sử thao tác.

### Mẫu ghi nhận mỗi lượt thử

| Mã ca và người thử | Bản ứng dụng, môi trường, dữ liệu | Kết quả thực tế và bằng chứng | Trạng thái | Lỗi, người xử lý, ngày thử lại |
| --- | --- | --- | --- | --- |
| KT-… | Phiên bản, máy, mã tệp hoặc bộ dữ liệu | Mã lần chạy, ảnh đã che thông tin, số đo hoặc phản hồi API | Chưa chạy | — |

Dùng các trạng thái **Chưa chạy**, **Đạt**, **Không đạt** và **Bị chặn**. Ghi nguyên nhân cho ca bị chặn. Khi thử lại, thêm lượt ghi nhận mới để giữ được kết quả trước sửa.

<a id="dieu-kien-phat-hanh"></a>
## Điều kiện phát hành bản thử nghiệm

- [ ] Đã ghi kết quả cho toàn bộ 40 ca. Các yêu cầu bắt buộc có bằng chứng đạt và không còn ca bị chặn ảnh hưởng đến luồng chính.
- [ ] Không còn lỗi gây lộ dữ liệu, gán sai người, mất tệp, tính sai chỉ số hoặc xuất nhầm kết quả. Lỗi còn lại phải có người phụ trách, tác động và phương án xử lý được ghi nhận.
- [ ] Có số đo hiệu năng đối chiếu mục tiêu, biên bản phục hồi và biên bản dùng thử của ba vai trò. Mọi sai lệch còn lại được xử lý hoặc ghi rõ trong quyết định nghiệm thu.
- [ ] Phạm vi dùng dữ liệu thực, người được xem kết quả, thời hạn lưu và cách xóa được đơn vị thử nghiệm xác nhận trước khi dùng dữ liệu của người tham gia trong vận hành.

Nếu bổ sung điểm chuyên biệt, phải thêm ca đối chiếu độc lập trên bộ chuẩn, gồm nhãn chưa biết, khoảng mất tín hiệu, ranh giới trạng thái và sai số cho phép của từng chỉ số. Các ca trên chỉ nghiệm thu bản phân tích mô tả và cách thông báo khi thiếu thông tin.
