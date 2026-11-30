# Đặc tả yêu cầu InternInsight

## 1. Mục tiêu và phạm vi

Tập trung dữ liệu thực tập từ sinh viên, giảng viên và doanh nghiệp; theo dõi tiến độ; chuẩn hóa đánh giá; tạo báo cáo phục vụ quản lý. Bản đầu hỗ trợ nghiệp vụ từ tạo đợt đến công bố kết quả và phân tích mô tả giữa các đợt.

Các quy tắc và ngưỡng trong tài liệu là đề xuất cần nhà trường xác nhận. Trạng thái lưu bằng mã tiếng Anh, giao diện hiển thị tiếng Việt.

## 2. Vai trò và phạm vi dữ liệu

Mỗi tài khoản có một vai trò trong phiên bản đầu. Không suy ra quyền chỉ từ vai trò: mọi tài nguyên phải được kiểm tra theo hồ sơ thực tập liên quan.

| Hành động | Admin | Sinh viên | Giảng viên | Người hướng dẫn doanh nghiệp |
| --- | --- | --- | --- | --- |
| Tài khoản, danh mục, cấu hình đợt | Toàn trường | Xem danh mục cần thiết | Xem danh mục cần thiết | Xem danh mục cần thiết |
| Hồ sơ cá nhân | Quản lý, không đọc mật khẩu | Của mình | Của mình | Của mình |
| Đăng ký thực tập | Xem, duyệt, yêu cầu sửa | Tạo/sửa/gửi của mình | Xem khi được phân công | Xác nhận hồ sơ giao cho mình |
| Phân công giảng viên/người hướng dẫn | Thực hiện | Xem | Xem | Xem |
| Kế hoạch thực tập | Xem | Soạn, gửi | Duyệt của sinh viên được giao | Xem hồ sơ được giao |
| Nhiệm vụ | Xem | Cập nhật kết quả được giao | Giao, duyệt nhiệm vụ mình giao | Giao, duyệt nhiệm vụ mình giao |
| Nhật ký và minh chứng | Xem | Tạo/gửi của mình | Xem của sinh viên được giao | Xác nhận hồ sơ được giao |
| Đánh giá | Cấu hình, theo dõi, công bố | Xem điểm đã công bố | Soạn/nộp đánh giá của mình | Soạn/nộp đánh giá của mình |
| Báo cáo cá nhân | Xem | Soạn/gửi của mình | Duyệt của sinh viên được giao | Xem bản đã duyệt thuộc hồ sơ được giao |
| Dashboard và xuất dữ liệu | Toàn trường | Dữ liệu cá nhân được phép | Sinh viên đang phụ trách | Hồ sơ được giao |
| Nhật ký kiểm toán | Xem | Không | Không | Không |

Người hướng dẫn doanh nghiệp không mặc nhiên xem toàn bộ sinh viên cùng công ty. Khi thay người hướng dẫn/giảng viên, người cũ mất quyền truy cập; tác giả của đánh giá và lịch sử phân công vẫn được bảo toàn. Admin có quyền đọc để hỗ trợ quản trị nhưng không viết thay nhận xét hay điểm của người đánh giá.

## 3. Yêu cầu chức năng

| ID | Chức năng | Điều kiện nghiệm thu chính |
| --- | --- | --- |
| FR-01 | Đăng nhập, đăng xuất, đổi mật khẩu | Tài khoản khóa không đăng nhập; phiên cũ bị thu hồi khi đổi mật khẩu |
| FR-02 | Quản lý người dùng và hồ sơ | Mã SV/GV, username, email không trùng; không trả password hash qua API |
| FR-03 | Quản lý khoa, ngành, lớp, doanh nghiệp | Không xóa cứng danh mục đã được tham chiếu; có trạng thái hoạt động |
| FR-04 | Quản lý đợt thực tập | Kiểm tra khoảng ngày, thời gian đăng ký, cấu hình giờ/ngày làm việc, điểm |
| FR-05 | Phân bổ sinh viên vào đợt | Chỉ sinh viên trong danh sách tham gia được tạo hồ sơ; không trùng |
| FR-06 | Đăng ký doanh nghiệp | Sinh viên lưu nháp/gửi hồ sơ với vị trí, công ty, mục tiêu; trả lại có lý do |
| FR-07 | Xác nhận tiếp nhận và phân công | Người hướng dẫn đúng công ty xác nhận; admin phân công GV rồi duyệt |
| FR-08 | Kế hoạch thực tập | SV gửi mục tiêu và kết quả dự kiến; GV duyệt hoặc trả lại có lý do |
| FR-09 | Nhiệm vụ | Người giao đặt ưu tiên/hạn; SV gửi kết quả; người giao xác nhận hoàn thành |
| FR-10 | Nhật ký | Một bản/ngày/hồ sơ; đủ công việc, công nghệ, giờ, kết quả và khó khăn |
| FR-11 | Xác nhận nhật ký | DN xác nhận hoặc trả lại; không sửa bản đã gửi/đã xác nhận |
| FR-12 | Minh chứng | Upload/xem/tải theo quyền đối tượng cha; tệp không có URL công khai |
| FR-13 | Đánh giá có trọng số | Kiểm tra đủ tiêu chí, điểm trong thang, trọng số bằng 100%; server tính điểm |
| FR-14 | Báo cáo cá nhân | SV gửi nội dung tổng kết và tệp PDF; GV duyệt hoặc yêu cầu sửa |
| FR-15 | Xét và công bố kết quả | Đủ điều kiện mới hoàn thành; bản đã công bố được khóa và lưu phiên bản |
| FR-16 | Dashboard theo vai trò | Chỉ tổng hợp dữ liệu trong phạm vi được phép, có bộ lọc đợt/ngành |
| FR-17 | Cảnh báo theo quy tắc | Nêu rõ nguyên nhân/ngưỡng/ngày tính, cập nhật khi dữ liệu thay đổi |
| FR-18 | Xuất dữ liệu | CSV/Excel cho thống kê, PDF cho kết quả cá nhân; áp dụng đúng bộ lọc/quyền |
| FR-19 | Thông báo trong hệ thống | Người nhận đọc và đánh dấu của mình; phát sinh sau giao dịch thành công |
| FR-20 | Lịch sử thao tác | Ghi người thực hiện, thời gian, đối tượng, hành động, lý do các bước quan trọng |
| FR-21 | Phản hồi sinh viên | Một bản/hồ sơ, các mức 1–5 cho môi trường, phù hợp ngành, áp dụng kiến thức, hướng dẫn |

## 4. Quy tắc nghiệp vụ

### 4.1. Đợt và hồ sơ

- BR-01: Ngày bắt đầu không sau ngày kết thúc. Thời hạn đăng ký kết thúc không sau ngày bắt đầu. Admin mở đợt khi có danh sách tham gia, bộ tiêu chí đã công bố và cấu hình hợp lệ.
- BR-02: Mỗi sinh viên có đúng tối đa một hồ sơ trong một đợt. Hồ sơ trả lại được sửa và gửi lại, không tạo hồ sơ thứ hai.
- BR-03: Hồ sơ phải có công ty đang hoạt động, người hướng dẫn thuộc công ty đó, xác nhận tiếp nhận, giảng viên đang hoạt động và kế hoạch được duyệt trước khi bắt đầu ghi nhật ký.
- BR-04: Không duyệt hai hồ sơ của cùng sinh viên có khoảng ngày đợt giao nhau. Kiểm tra trong giao dịch có khóa theo sinh viên để chống hai yêu cầu duyệt đồng thời.
- BR-05: Khi công ty thay đổi trước duyệt, xóa hiệu lực xác nhận tiếp nhận cũ và chọn lại người hướng dẫn. Sau duyệt, đổi công ty ngoài phạm vi bản đầu; hủy hồ sơ có lý do để xử lý theo quy định trường.
- BR-06: Đợt đóng là chỉ đọc, ngoại trừ luồng đính chính kết quả có phê duyệt riêng theo BR-22. Không tự động đóng đợt chỉ vì đã qua ngày kết thúc; admin đóng sau khi xử lý các hồ sơ chưa có kết quả.

### 4.2. Thu thập dữ liệu và tiến độ

- BR-07: Ngày nhật ký nằm trong đợt, không ở tương lai; giờ làm việc > 0 và ≤ 12/ngày theo mặc định. SV có thể bổ sung nhật ký quá khứ khi hồ sơ ACTIVE; hệ thống lưu cả ngày công việc và thời điểm nộp để xác định nộp muộn.
- BR-08: Nhật ký DRAFT hoặc RETURNED được sửa; SUBMITTED và APPROVED bị khóa. Người hướng dẫn được giao hiện tại quyết định xác nhận/trả lại; trả lại cần lý do.
- BR-09: Chỉ giờ và ngày của nhật ký APPROVED được tính là đã xác nhận. Số bản đã gửi và đang chờ duyệt được hiển thị riêng.
- BR-10: Nhiệm vụ DONE chỉ sau người giao xác nhận kết quả. SV không tự đánh dấu hoàn thành. Nhiệm vụ CANCELED không nằm trong mẫu số; hủy phải có lý do.
- BR-11: Tỷ lệ nhiệm vụ = DONE / số nhiệm vụ không hủy × 100. Không có nhiệm vụ thì trả `null` và hiển thị “Chưa có nhiệm vụ”.
- BR-12: Tiến độ giờ = min(100, giờ được xác nhận / giờ yêu cầu × 100). Đây là chỉ số tiến độ chính, tách biệt tỷ lệ nhiệm vụ và tỷ lệ nhật ký để không gộp các đại lượng khác nhau.
- BR-13: Số ngày nhật ký kỳ vọng = ngày làm việc theo lịch cấu hình của đợt từ ngày bắt đầu đến min(hôm qua, ngày kết thúc), trừ ngày nghỉ. Nhật ký thiếu = số ngày kỳ vọng chưa có bản SUBMITTED hoặc APPROVED. Bản RETURNED vẫn là chưa nộp hợp lệ.
- BR-14: Nhiệm vụ quá hạn khi deadline < thời điểm hiện tại và trạng thái TODO/IN_PROGRESS/RETURNED. SUBMITTED quá hạn xử lý được hiển thị là “chờ xác nhận”, không quy kết SV chưa nộp; thời điểm SV gửi vẫn lưu để thống kê nộp muộn.

### 4.3. Điểm và công bố kết quả

- BR-15: Bộ tiêu chí có phiên bản DRAFT/PUBLISHED. Mỗi đợt gắn một phiên bản riêng cho GV và DN. Phiên bản đã PUBLISHED là bất biến, thay đổi bằng cách tạo phiên bản mới cho đợt tương lai.
- BR-16: Trọng số từng bộ tiêu chí và trọng số nguồn GV/DN đều phải cộng đúng 100%. Mỗi điểm tiêu chí nằm trong [0,10]; thiếu điểm thì không được nộp đánh giá.
- BR-17: Điểm nguồn = Σ(trọng số tiêu chí × điểm tiêu chí) / 100. Điểm cuối = (điểm DN × 40 + điểm GV × 60) / 100 theo mặc định. Tính bằng decimal, chỉ làm tròn HALF_UP đến hai chữ số khi lưu điểm cuối; không tính ở frontend.
- BR-18: Thiếu một nguồn đánh giá thì điểm cuối là `null`, trạng thái “Chưa đủ đánh giá”; không quy đổi thành 0 và không phân bổ lại trọng số.
- BR-19: Cả GV và DN nộp đánh giá độc lập. Trước công bố, admin có thể trả lại đánh giá kèm lý do; lần gửi trước được lưu bất biến. SV và phía DN không thấy điểm GV chưa công bố; mỗi người chỉ xem đánh giá của chính mình trước công bố.
- BR-20: Điều kiện hoàn thành đề xuất: đủ giờ yêu cầu, đủ nhật ký APPROVED theo lịch cả đợt, có ít nhất một nhiệm vụ không hủy và tất cả đã DONE, báo cáo APPROVED, đủ hai đánh giá SUBMITTED, điểm cuối ≥ 5/10. Cấu hình được cố định khi mở đợt. Không đủ thì kết quả INCOMPLETE, không được hiển thị COMPLETED.
- BR-21: GV xác nhận đủ điều kiện/chưa đủ điều kiện với ghi chú, admin công bố kết quả. Hồ sơ INCOMPLETE kết thúc kỳ xét hiện tại; không cho ghi bù sau công bố trong bản đầu.
- BR-22: Đính chính sau công bố không ghi đè: admin mở yêu cầu sửa có lý do, trả lại nguồn cần sửa; người đánh giá gửi lại; GV xét lại; admin công bố phiên bản kết quả mới. Kết quả cũ vẫn có hiệu lực cho đến khi phiên bản mới được công bố. Chỉ cho đính chính điểm/kết luận, không mở lại nhật ký/nhiệm vụ/báo cáo.

### 4.4. Thông báo và dữ liệu lịch sử

- BR-23: Phát thông báo khi được phân công, giao nhiệm vụ, trả lại/xác nhận nhật ký, trả lại báo cáo, yêu cầu sửa điểm và công bố kết quả. Thông báo đọc lại không tạo thao tác nghiệp vụ.
- BR-24: Mọi thao tác duyệt, trả lại, hủy, phân công, gửi điểm, công bố và tải báo cáo nhạy cảm có audit log. Không ghi mật khẩu, token, nội dung tệp vào log.
- BR-25: Lưu lịch sử phân công và giữ liên kết tác giả của đánh giá. Số liệu kết quả dùng phiên bản công bố mới nhất tại thời điểm truy vấn; bản PDF cũ giữ số phiên bản của nó.
- BR-26: Dữ liệu ngành/lớp của sinh viên được chụp tại thời điểm phê duyệt hồ sơ để chuyển lớp sau này không làm thay đổi thống kê kỳ cũ.

## 5. Dashboard và định nghĩa chỉ số

Mọi phản hồi phân tích trả `asOf`, bộ lọc và quy mô mẫu. Không có dữ liệu trả `null` cho trung bình/tỷ lệ không có mẫu số; số lượng có thể bằng 0.

| Chỉ số | Định nghĩa |
| --- | --- |
| Sinh viên tham gia | Số `period_participants` của đợt được chọn |
| Đã có nơi thực tập | Hồ sơ đã được admin duyệt, kể cả đã hoàn thành/chưa hoàn thành; không tính hồ sơ hủy |
| Tỷ lệ có nơi | Đã có nơi / sinh viên tham gia |
| Tỷ lệ hoàn thành | Số kết quả hiện hành COMPLETED / số hồ sơ đã duyệt không hủy; nêu rõ bao nhiêu hồ sơ chưa xét |
| Điểm trung bình | Trung bình điểm cuối của kết quả đã công bố, bao gồm INCOMPLETE nếu có đủ điểm; loại `null` và trả số mẫu |
| Số SV cần hỗ trợ | Số SV có ít nhất một cảnh báo đang hiệu lực, không cộng trùng người |
| Chất lượng công ty | Số tiếp nhận, tỷ lệ hoàn thành, điểm trung bình, phản hồi và số mẫu từng chỉ số |
| Kỹ năng | Trung bình từng tiêu chí DN trên cùng phiên bản bộ tiêu chí; không gộp tiêu chí khác nghĩa giữa các kỳ |

Cảnh báo mặc định: không có nhật ký hợp lệ trong 3 ngày làm việc gần nhất; có nhiệm vụ quá hạn; tiến độ giờ thấp hơn tiến độ lịch từ 20 điểm phần trăm sau ít nhất 5 ngày làm việc. Tiến độ lịch = số ngày làm việc đã qua / số ngày làm việc cả đợt. Các ngưỡng được lưu theo đợt; không hiển thị “xác suất rủi ro” vì chưa dùng mô hình dự đoán.

So sánh học kỳ chỉ dùng các đợt có điều kiện và thang điểm tương đương, hoặc hiển thị rõ khác biệt. Thống kê phản hồi chỉ hiển thị tổng hợp khi có ít nhất 5 phản hồi trong nhóm; admin vẫn quản lý bản gốc.

## 6. Yêu cầu phi chức năng

| ID | Yêu cầu và cách xác minh |
| --- | --- |
| NFR-01 | HTTPS khi triển khai; hash mật khẩu bằng BCrypt; API kiểm tra cả vai trò và quyền sở hữu |
| NFR-02 | Đăng nhập sai tối đa 5 lần/15 phút theo tài khoản và IP trong bản cấu hình đầu; kiểm thử giới hạn và mở lại |
| NFR-03 | Mục tiêu p95 API danh sách < 1 giây, dashboard < 2 giây với 2.000 SV/đợt, 100 người dùng đồng thời; đo trên hạ tầng được ghi nhận |
| NFR-04 | Phân trang mặc định 20, tối đa 100; xuất đồng bộ tối đa 10.000 dòng, vượt mức yêu cầu lọc hẹp hơn |
| NFR-05 | Lưu thời điểm bằng timestamptz/UTC; hiển thị Asia/Ho_Chi_Minh; ngày nhật ký là DATE theo lịch địa phương |
| NFR-06 | Giao dịch bảo vệ duyệt hồ sơ, xác nhận và điểm; optimistic locking chống ghi đè thay đổi đồng thời |
| NFR-07 | Sao lưu CSDL và tệp mỗi ngày, đề xuất RPO 24 giờ/RTO 4 giờ; thử phục hồi trước nghiệm thu |
| NFR-08 | Giao diện tiếng Việt, dùng được trên điện thoại, có nhãn biểu mẫu, thao tác bàn phím và thông báo lỗi dễ hiểu |
| NFR-09 | Tệp private, kiểm tra loại thật/dung lượng, giới hạn download theo hồ sơ; không phục vụ tệp đang cách ly |
| NFR-10 | Thời hạn lưu hồ sơ và quy trình xóa phải được trường xác nhận trước vận hành; bản đầu không có tự động xóa lịch sử |

## 7. Kịch bản nghiệm thu trọng yếu

1. SV A thay ID URL để đọc/sửa nhật ký SV B: từ chối, kể cả file và endpoint xuất báo cáo.
2. DN A truy cập hồ sơ cùng công ty nhưng chưa được giao: từ chối; đổi người hướng dẫn làm mất quyền người cũ.
3. Hai request duyệt hồ sơ trùng lịch đến đồng thời: tối đa một thành công.
4. Nhật ký giờ âm, ngày ngoài đợt, tương lai hoặc trùng ngày: bị từ chối; trả lại rồi sửa/gửi lại giữ được lịch sử.
5. SV gửi nhiệm vụ chưa được xác nhận: chưa tăng số DONE; nhật ký chờ duyệt chưa tăng giờ xác nhận.
6. Bộ tiêu chí thiếu trọng số hoặc tổng khác 100: không công bố được; sửa phiên bản đang dùng bị từ chối.
7. Điểm DN 8, GV 9, tỷ lệ 40/60: điểm cuối 8,60; thiếu GV: `null`, không công bố hoàn thành.
8. Đủ điểm nhưng báo cáo chưa duyệt hoặc thiếu giờ: chỉ được xét INCOMPLETE; công bố COMPLETED bị từ chối.
9. Sửa điểm đã công bố bằng API thông thường: từ chối; đính chính tạo phiên bản mới, giữ bản cũ và người phê duyệt.
10. Dashboard và CSV cùng bộ lọc cho cùng tổng số; tài khoản GV/DN không xuất được dữ liệu ngoài phạm vi.
11. Đợt không có người tham gia: biểu đồ không lỗi chia 0; hiển thị “Chưa có dữ liệu”.
12. Tệp vượt giới hạn/giả MIME bị từ chối; tệp đang cách ly hoặc thuộc người khác không tải được.

## 8. Ngoài phạm vi phiên bản đầu

ML dự đoán điểm/rủi ro, AI sinh báo cáo, Skill Gap theo yêu cầu tuyển dụng, tự đánh giá có tính điểm, SSO, email/SMS, chat, cổng tuyển dụng, nhập Excel hàng loạt, xử lý chuyển doanh nghiệp sau duyệt. Mô hình dữ liệu đánh giá không mặc định dùng tiêu chí làm yêu cầu kỹ năng tuyển dụng.
