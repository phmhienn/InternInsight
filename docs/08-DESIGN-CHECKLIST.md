# Nội dung thiết kế bắt buộc cho website Focus và Sleep

Danh mục này dùng để duyệt thiết kế ở tuần 1 và 2, sau đó kiểm tra lại trên sản phẩm ở từng [Phase triển khai](07-IMPLEMENTATION-PLAN.md). “Bắt buộc” ở đây là phạm vi đề xuất để đáp ứng [17 yêu cầu của dự án](01-SRS.md). Có thể gộp nhiều chức năng trong một trang hoặc nhiều tài liệu trong một tệp.

## Mười hạng mục cần có

Kết quả triển khai tuần 2 nằm trong [hồ sơ TK-03 đến TK-10](10-PHASE-2.md) và [biên bản đối chiếu](phase-2/verification.md). Cột cuối dưới đây ghi hiện trạng khi lập kế hoạch.

| Mã | Sản phẩm thiết kế | Nội dung cần giao và cách duyệt | Điểm xuất phát |
| --- | --- | --- | --- |
| TK-01 | Phạm vi, vai trò và ca sử dụng | Xác định người được đo, người thao tác, nghiên cứu, lịch ngày và quyền đọc, nộp, duyệt, xuất. Đi thử cả tự nộp và nộp thay, kể cả người không có tài khoản. | [SRS](01-SRS.md) và [Use Case](02-USE-CASES.md) đã có |
| TK-02 | Từ điển dữ liệu và chỉ số | Với mỗi cột ghi kiểu, định dạng, đơn vị nếu biết, mã thiếu, kiểm tra và ví dụ sai. Với mỗi chỉ số ghi công thức, mẫu số, đơn vị, quy tắc làm tròn, số mẫu và lý do có thể thiếu. | [Khảo sát](00-SAMPLE-DATA.md) và [phân tích](06-ANALYSIS.md) đã có một phần |
| TK-03 | Điều hướng và bản mẫu giao diện | Vẽ luồng từng vai trò, dựng bản mẫu có thể thao tác trên máy tính và điện thoại. Phải đi được từ chọn người, chọn ngày đến xem kết quả và xử lý tệp lỗi. | [Kiến trúc](04-ARCHITECTURE.md) mới có danh sách trang và phác thảo kết quả |
| TK-04 | Luồng nghiệp vụ và trạng thái | Hoàn thiện sơ đồ hoạt động, trình tự giữa trình duyệt, API, kho tệp và tiến trình nền. Thể hiện mất kết nối, gửi lại, hủy, thay bản, duyệt lại và cách ly. | [Sơ đồ trạng thái](02-USE-CASES.md) và trình tự bên dưới |
| TK-05 | Cấu trúc cơ sở dữ liệu và tệp | Chuyển ERD logic thành bảng vật lý với kiểu, khóa, trường bắt buộc, chỉ mục, phiên bản, ràng buộc cùng phiên và giao dịch khi ghi đồng thời. Ánh xạ tệp gốc, ảnh, kết quả và bản xuất vào kho riêng tư. | [ERD](03-DATABASE.md) đã có, cần migration từ Phase 3 |
| TK-06 | Hợp đồng API | Ghi phương thức, đường dẫn, dữ liệu bắt buộc, quyền, trạng thái hợp lệ, giới hạn, ví dụ trả về và lỗi. Quy định cách nhận lại cùng kết quả nếu gửi lặp. Chốt OpenAPI theo từng nhóm chức năng. | [Danh sách API](05-REST-API.md) cần bổ sung cấu trúc yêu cầu và phản hồi đầy đủ |
| TK-07 | Kiểm tra và phân tích nền | Ghi rõ lỗi nào chặn toàn bộ tệp, lỗi nào chỉ chặn một chỉ số. Gắn phiên bản dữ liệu, thông tin phiên, phương pháp và kết quả. Mô tả thử lại, chống ghi đè và hủy tác vụ. | [Quy tắc phân tích](06-ANALYSIS.md) cần bộ dữ liệu có đáp án |
| TK-08 | Biểu đồ và báo cáo | Chốt tên chỉ số, trục, đơn vị, bộ lọc, cách gộp ngày và ví dụ kết quả. Dựng mẫu CSV, XLSX, PDF cho bản xem trước, đã duyệt và lịch sử. | Cần mẫu xuất để so với giao diện |
| TK-09 | Quyền riêng tư và vận hành | Sơ đồ triển khai, quyền từng dịch vụ, giới hạn tải, nhật ký thao tác, thu hồi quyền, cách ly, sao lưu và phục hồi. Ghi người quyết định phạm vi đồng ý, thời hạn lưu và quy trình xóa dữ liệu thực. | [Kiến trúc](04-ARCHITECTURE.md) cần thông số môi trường và hướng dẫn thao tác |
| TK-10 | Kiểm thử và nghiệm thu | Nối yêu cầu với ca thử, dữ liệu đầu vào, đáp án độc lập, người kiểm tra, bằng chứng và điều kiện phát hành. Đánh dấu rõ mục tiêu hiệu năng chưa đo. | [Kế hoạch kiểm thử](09-TEST-PLAN.md) dùng để ghi kết quả khi có ứng dụng |

## Các màn hình và trạng thái cần thiết

Người tham gia mặc định vào lịch của mình. Nhân viên vào danh sách người được giao và chọn người trước khi nộp thay. Quản trị viên vào trang quản lý nghiên cứu. Trên trang phiên đo, luôn giữ mã người, ngày thử nghiệm, loại Focus hoặc Sleep và bản CSV đang xem ở vùng dễ thấy.

| Màn hình hoặc nhóm chức năng | Nội dung và thao tác chính | Trường hợp phải thể hiện trên bản mẫu |
| --- | --- | --- |
| 1. Đăng nhập và tài khoản | Đăng nhập, đổi mật khẩu tạm, đăng xuất, xem vai trò | Sai thông tin, tài khoản khóa, hết phiên khi đang tải |
| 2. Tổng quan và lịch ngày | Chọn nghiên cứu, người, khoảng ngày. Hiện số phiên đã nộp so với kế hoạch, QC, đang xử lý và đã duyệt | Chưa có lịch, chưa đến ngày, thiếu phiên, nhiều phiên cùng loại, đã nộp nhưng QC bị chặn |
| 3. Tạo và sửa phiên | Chọn loại đo, ngày, múi giờ, thời gian, thiết bị, điều kiện âm thanh. Xác nhận người được đo và người đang thao tác | Nộp thay, qua nửa đêm, giờ kết thúc sai, thiếu thông số thiết bị, nghiên cứu đã đóng |
| 4. Tải CSV và ảnh | Tên, dung lượng, loại tệp, tiến độ, dừng, tiếp tục, hủy, trạng thái xác minh | Sai loại, quá dung lượng, chọn lại nhầm tệp, mất mạng, mất quyền, ảnh chưa sẵn sàng |
| 5. Chi tiết phiên và phiên bản | CSV đang dùng, bản mới, người nộp, ngày nộp, ảnh, lịch sử thay đổi và lựa chọn bản | Bản trùng, bản thay thế chưa chọn, thông tin phiên thay đổi sau duyệt |
| 6. Check data | Kết quả kiểm tra chất lượng (QC), số lỗi, cột, dòng mẫu, bước khắc phục, nhóm chỉ số tính được | Tệp hợp lệ, có cảnh báo, bị chặn, cần bổ sung thời gian hoặc thay CSV |
| 7. Analyze data và kết quả | Trạng thái xử lý, thử lại nếu được phép, số mẫu, thống kê ch1/ch2, phân bố mã, biểu đồ, ảnh tham chiếu tách riêng | Chờ xử lý, đang chạy, lỗi hạ tầng, đã hủy, kết quả một phần, chưa xác định đơn vị hoặc điểm |
| 8. Duyệt kết quả | Xem dữ liệu nguồn, phương pháp, QC, điểm còn thiếu. Ghi lý do chấp nhận hoặc từ chối, sau đó chọn bản chính thức | Chưa duyệt, bị từ chối, đã chọn, sai phiên bản khi hai người cùng duyệt |
| 9. So sánh theo ngày | Lọc loại phiên, âm thanh, phương pháp và chỉ số. Hiện số phiên, độ bao phủ nếu tính được và các ngày thiếu | Hai phương pháp không tương thích, các phiên chồng giờ, ngày trống và giá trị 0 |
| 10. Xuất báo cáo | Chọn phiên bản kết quả, chế độ xuất, định dạng, theo dõi tác vụ và tải tệp | Bản xem trước, bản hiện hành, bản lịch sử, quyền bị thu hồi khi đang xuất |
| 11. Quản trị | Tài khoản, nghiên cứu, người tham gia, phân công, lịch thu, cấu hình phân tích, nhật ký và cách ly phiên | Hồ sơ không có tài khoản, đóng hoặc mở lại đợt, phiên gán sai, phương pháp đã công bố bị khóa |

**Yêu cầu dùng chung.** Tất cả biểu mẫu có nhãn, chỉ rõ trường bắt buộc và lỗi ngay cạnh trường. Hỗ trợ bàn phím, trạng thái lấy nét và đọc thông tin mà không phải nhận biết màu. Có trạng thái đang tải, rỗng, thất bại và cách tiếp tục phù hợp. Biểu đồ có bảng số liệu hoặc phần tóm tắt tương đương. Trên điện thoại vẫn thấy người được đo và ngày trước khi xác nhận nộp.

## Dữ liệu tối thiểu và nguồn xác nhận

| Nhóm | Bắt buộc cho luồng thu thập | Có thể bổ sung hoặc do hệ thống xác định |
| --- | --- | --- |
| Danh tính và lịch | Nghiên cứu đang mở, người tham gia hợp lệ, loại phiên, ngày thử nghiệm và múi giờ | Tài khoản đang đăng nhập xác định người nộp. Máy chủ ghi thời điểm tải và lịch sử thao tác |
| Thời gian | Ngày thử nghiệm được người nộp xác nhận | Khi có giờ bắt đầu và kết thúc phải kèm ngày và độ lệch múi giờ. Thiếu mốc tin cậy thì khóa phép tính phụ thuộc thời gian |
| Thiết bị và âm thanh | Chọn có âm thanh, không có hoặc chưa biết | Model, firmware, tần số, đơn vị, bài nghe, thứ tự, thời lượng dự kiến và thực tế nếu biết |
| Tệp | Một CSV cho mỗi bản dữ liệu. Hai cấu trúc cột theo [tệp mẫu](00-SAMPLE-DATA.md) | Ảnh PNG/JPG, ngày trên ảnh, ghi chú và số liệu ứng dụng do người dùng xác nhận. Máy chủ tính SHA-256 |
| Kết quả | Mã lần chạy, bản CSV, phiên bản thông tin và phương pháp, trạng thái từng chỉ số, giá trị hoặc lý do thiếu | Hiển thị số mẫu dùng và loại, đơn vị đã biết, ngày tính, người duyệt và trạng thái lựa chọn |

Ứng dụng gợi ý ngày từ tên tệp, cho người nộp xác nhận. Với phiên bắt đầu tối 29/10 và kết thúc sáng 30/10, lịch mặc định xếp phiên vào ngày 29/10. Giữ ngày 30/10 trên ảnh tham chiếu và thời điểm tải lên ở hai trường riêng.

## Trình tự tải và phân tích tự động

Sơ đồ mô tả cấu hình mặc định bật tự phân tích. Các nhánh xử lý gián đoạn và thử lại được kiểm tra ở Phase 4 và 5.

```mermaid
sequenceDiagram
    actor U as Người nộp
    participant UI as Trình duyệt
    participant API as API
    participant S as Kho tệp
    participant DB as PostgreSQL
    participant W as Tiến trình nền
    U->>UI: Xác nhận người, ngày và loại phiên
    UI->>API: Khởi tạo tải tệp
    API->>DB: Kiểm tra phân công và trạng thái phiên
    API->>S: Tạo lượt tải từng phần
    API-->>UI: Mã lượt tải và URL có hạn
    loop Các phần còn thiếu
        UI->>S: Gửi phần dữ liệu
    end
    UI->>API: Yêu cầu hoàn tất
    API->>S: Đối chiếu phần, kích thước và ghép tệp
    API->>DB: Lưu bản CSV và tạo tác vụ QC
    API-->>UI: Trả mã tác vụ
    W->>DB: Nhận quyền xử lý tác vụ
    W->>S: Đọc tệp theo từng phần
    alt Dữ liệu bị chặn
        W->>DB: Lưu lỗi và cách khắc phục
    else Có chỉ số đủ điều kiện
        W->>DB: Lưu QC và tạo tác vụ phân tích
        W->>S: Lưu dữ liệu đồ thị
        W->>DB: Ghi chỉ số và phiên bản đầu vào
    end
    UI->>API: Xem trạng thái hoặc mở lại phiên
    API-->>UI: Trả QC và kết quả theo quyền
```

## Các quyết định cần thể hiện nhất quán

- **Mất kết nối khi tải.** Khi kết nối lại, API xác minh người nộp còn quyền, hỏi kho tệp phần nào đã nhận và chỉ cấp lại quyền tải phần thiếu. Nếu đã ghép tệp nhưng mất phản hồi, kiểm tra trạng thái trước khi thử lại.
- **Chất lượng dữ liệu.** Một tác vụ kiểm tra chạy thành công vẫn có thể kết luận tệp bị chặn. Nếu thiếu bảng mã, chỉ số phụ thuộc nhãn hiển thị “Chưa tính được” kèm lý do. Thống kê số học đủ điều kiện vẫn hiển thị.
- **Đồ thị và đơn vị.** Khi chưa biết thời gian từng mẫu, trục ngang dùng thứ tự mẫu. Hiện số dòng theo mã gốc, giữ khoảng thiếu và ghi rõ phương pháp rút gọn. Tính chỉ số trên dữ liệu gốc theo quy tắc đã công bố.
- **Phiên bản và báo cáo.** Tách hành động chọn bản CSV khỏi chọn kết quả đã duyệt. Kết quả hiện hành phải khớp bản CSV, thông tin phiên và quyết định duyệt mới nhất. Bản xuất ghi thời điểm, phạm vi, mã lần chạy, phương pháp, đơn vị, số mẫu và lý do thiếu. Tệp lịch sử giữ dấu nhận biết riêng.
- **Sai người và mất quyền.** Kiểm tra quyền ở cả giao diện, API và khi tải tệp. Quản trị viên có thể cách ly phiên gán sai, ngừng xử lý liên quan và ghi lý do. Mọi báo cáo chứa phiên bị cách ly đều ngừng chia sẻ.

## Phần có thể để sau

Nhận dạng tự động nội dung ảnh, đồng bộ trực tiếp với thiết bị và dự đoán bằng mô hình học máy nằm ngoài phạm vi 12 tuần. Chỉ bổ sung điểm Focus, Sleep hoặc thời lượng nhãn khi đủ đầu vào và có phép kiểm chứng riêng theo [quy trình phân tích](06-ANALYSIS.md).
