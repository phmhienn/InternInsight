# Thu thập và phân tích theo người, đêm và phiên thử nghiệm

**Đối chiếu ngày 14/12/2026.** Đề xuất mỗi người có một hồ sơ cho mỗi đêm thử nghiệm trong nghiên cứu. Một đêm có thể có nhiều phiên Focus, Sleep hoặc chỉ có một loại. Người tham gia điền phiếu trước, thực hiện bài đo, điền phiếu sau. Nhân viên có thể nộp tệp thay. Nếu thiếu một phần, hệ thống vẫn lưu các phần còn lại và chỉ tính chỉ số đủ dữ liệu.

[Mở bản mẫu](../prototype/index.html) → **Khảo sát**. Xem thêm [quy trình phân tích tín hiệu](06-ANALYSIS.md) và [công cụ tính lại các bảng dưới đây](../tools/audit_utt.py).

## 1. Chọn nguồn và tránh đếm trùng

| Nguồn đã đọc | Đơn vị và phạm vi | Cách dùng |
| --- | --- | --- |
| [UTT-part 2 trên Drive](https://drive.google.com/drive/folders/11WQR0EqIQpEk7NhaFgF-4ps8XV75GCB0) | 10 bảng cá nhân, 1 [bảng tổng hợp SART2](https://docs.google.com/spreadsheets/d/1Tuj-F-IwFi9Dl5Yi5hpRVCXSFXVdIlxuh4bCHCfX-tQ/edit). Bảng 01_Session_Data có 187 dòng, khớp tập khóa người và ngày của 10 bảng cá nhân. | Dùng bảng tổng hợp làm danh mục đối chiếu. Không cộng thêm 187 dòng cá nhân. Chín bảng cá nhân có 53 cột, một bảng 44 cột và khác cách mã hóa. Ánh xạ theo tên và phiên bản cột. |
| [UTT-part 2 · Kết quả và phương pháp](https://docs.google.com/spreadsheets/d/1vsjOii668z0yFqGG7IR_k-ZqNjvNYo4lcIwCkM5vSVg/edit?gid=1221950062#gid=1221950062) | Kết quả tiếng Anh và tiếng Việt, phương pháp và hai bảng truy vết trong Results (EN) mang tiêu đề SLEEP SESSION và FOCUS SESSION. Mỗi bảng truy vết có 187 khóa người–đêm. | Dùng hai bảng truy vết để tính lại độ phủ, liên kết phiếu và đối chiếu chỉ số. Hai bản ngôn ngữ không tạo thêm quan sát. Dùng methods test để đọc quy tắc, phụ lục C để đối chiếu khoảng tin cậy. |
| [Thống kê report](https://docs.google.com/spreadsheets/d/1vZ01BpK7Wfv_e0QW3uudksabSglD0iEgFQu1iUT2OMo/edit?gid=387504467#gid=387504467) | Final dòng 67–253, sleep, focus, phân tích, mục 7, Tổng hợp phản hồi, response. Final khớp đủ 187 khóa với SART2. Trang response có 10 bảng hỏi nền, mỗi người đủ 12 câu. | Đối chiếu báo cáo cũ, điều kiện đo, dòng tệp, cờ chất lượng và bảng hỏi nền. Không nối các trang báo cáo như dữ liệu độc lập. |
| Bộ VKIST trên máy | 3 tệp phản hồi gốc ở Form Phản Hồi, 15 CSV trong sart_hien05, mã report_sart.py và [mẫu thiết bị 29/10](00-SAMPLE-DATA.md). | Kiểm tra thực tế cách ghi giờ, cách mã hóa, mẫu số và độ khớp. Các CSV SART cục bộ thuộc một người. Không suy rộng kiểm chứng này sang cả nhóm. |

Dữ liệu tổng hợp có **10 người, 187 đêm**, từ 08/09 đến 13/11/2026. Trong đó 157 đêm có cả hai điểm App, 154 đêm có cả hai điểm và thời gian phản hồi SART. Khóa người–ngày duy nhất trong lần xuất này. Website cần thêm mã phiên vì có thể đo lại cùng ngày.

**Các lần xuất khác nhau.** Trang phân tích ghi 793 phản hồi gồm 312 trước, 172 sau Focus, 309 sau Sleep. Bản trên máy có 762 phiếu gồm 300, 165 và 297 tương ứng, chỉ tới ngày 05–06/11. Có một mã trước buổi ngoài 10 mã chuẩn sau khi bỏ khoảng trắng hai đầu và chuyển chữ thường. Không coi chênh 31 phiếu là 31 lần bỏ thử nghiệm. Khi đối chiếu số dòng do UTT tham chiếu và mã người, xác minh được 178/184 phiếu trước riêng biệt, 160/166 sau Focus, 157/163 sau Sleep. Có một dòng Sleep nằm trong bản trên máy nhưng sai mã người, cần xem lại nguồn. Các liên kết còn thiếu nằm ngoài số dòng của bản cục bộ.

Thư mục và hai bảng mở được khi chưa đăng nhập trong lần kiểm tra này. Đề nghị chủ dữ liệu rà soát quyền chia sẻ trước khi thu thêm phản hồi. Không đưa bản ghi cá nhân, tên, ảnh hay tệp tải xuống vào mã nguồn. Tài liệu này chỉ trình bày số tổng hợp.

## 2. Bài học từ dữ liệu

### Phiếu nào thực sự đi cùng phiên đo?

Tính trên 187 đêm trong từng bảng truy vết UTT. “Có phiếu” nghĩa là có tham chiếu dòng nguồn, chưa bảo đảm mọi câu đều được trả lời.

| Điều kiện | Focus | Sleep |
| --- | ---: | ---: |
| Đã ghép phiếu trước | 166 | 178 |
| Đã ghép phiếu sau | 166 | 163 |
| Có cả trước và sau | 157 | 159 |
| Có cả hai phiếu và điểm App | 149 | 156 |
| Có cả hai phiếu, điểm App và qua bộ lọc App | 140 | 126 |
| Có điểm App, bất kể có phiếu | 164 | 180 |
| Qua bộ lọc App, bất kể có phiếu | 153 | 136 |

Có 142 đêm đủ tham chiếu trước và sau cho cả hai loại. **160 phiếu trước được dùng cho cả hai bài**. Hai con số 166 ở Focus không phải cùng tập đêm. Chỉ 157 có đủ hai phiếu. Cần đếm giao theo khóa và theo từng chỉ số.

**Đối chiếu trước và sau Focus.** 137 cặp thuộc 10 người có liên kết UTT theo giờ kết thúc, tìm được cả hai dòng trên máy, khớp mã người, thời điểm phiếu trước sớm hơn phiếu sau và Q2 sau trùng bảng truy vết. Trung bình mức tập trung trước buổi là **6,61/10**, tự đánh giá trong bài sau khi làm là **6,88/10**. Chênh theo cặp khoảng +0,27 điểm. Tính chênh trung bình cho từng người rồi cho 10 người trọng số bằng nhau được **+0,30 điểm**. Hai câu hỏi khác mốc tham chiếu. Đây là so sánh mô tả cho tập ghép được, chưa chứng minh bài tập hoặc âm thanh làm tăng tập trung. Lần thu mới nên hỏi cùng một câu “Ngay lúc này bạn tập trung ở mức nào?” ở cả hai mốc, giữ riêng câu về cả bài để so với dữ liệu cũ.

### Đối chiếu tự đánh giá với ứng dụng

| Đối chiếu theo UTT | Kết quả | Quy tắc |
| --- | ---: | --- |
| Focus App với tự chấm | 99/157 = 63,1% | Trị tuyệt đối của App trừ 10 × Q2 không quá 20. Nếu ngưỡng 10 thì 62/157, ngưỡng 30 thì 135/157. |
| Vào giấc | 57/159 = 35,8% | Phút do App báo thuộc khoảng người dùng chọn. Chỉ dùng cặp đủ dữ liệu. |
| Giờ dừng ghi gần giờ thức tự báo | 120/144 = 83,3% | Chênh lệch tối đa 15 phút. Giờ dừng ghi chỉ là mốc đối chiếu, không xác nhận thời điểm thức thật. |
| Đồng ý với báo cáo Sleep | 146/162 = 90,1% | Trong 162 phản hồi có 14 không đồng ý và 2 khác/chưa rõ. Đây là ý kiến về báo cáo nói chung. |

Người dùng có thể đồng ý với báo cáo tổng thể nhưng ước lượng giờ vào giấc khác App. Hiển thị riêng các tỷ lệ cùng tử số và mẫu số. Không gọi chúng là độ chính xác của thiết bị. Cùng tiêu chí Focus, Final cũ ghi 93/155. Bảng ghép lại đánh dấu 7 Q2 khác Final. Sleep cũ ghi 59/180 cho vào giấc và 169/186 cho mức đồng ý. Lưu lần xuất, quy tắc ghép và phiên bản mã hóa để tái hiện cả hai.

### Ba vấn đề cần xử lý trước khi tự động phân tích

1. **Sleep Score.** Có 15 giá trị từ 102 đến 115 trong bảng truy vết nhưng cùng khóa ở Final là 100. Tab phương pháp ghi nhận ảnh App có điểm 115, chưa xác định trần và công thức. Giữ nguyên điểm nguồn, thêm cờ cần xác nhận. Không ép về 100 hay tự dựng điểm từ tín hiệu. Trung bình theo 180 điểm của bản ghép là 74,06 điểm App, không diễn giải là phần trăm.
2. **SART.** Trong 15 CSV đã đối chiếu theo mã và ngày, mỗi tệp có 5 block chính, 375 lượt thử và 5 dòng tự chấm sau khi loại luyện tập. Khi tính cả dòng tự chấm như cách nhóm tất cả dòng theo block trong report_sart.py, tái hiện được cả độ chính xác và thời gian phản hồi ở 15/15 phiên. Trung bình theo phiên là 95,84% và 381,10 ms. Lọc đúng dòng lượt thử cho 97,12% và 370,61 ms. Điểm chú ý tự chấm trung bình 3,47 ở cả hai cách. Cần giữ hai phiên bản tính, xác nhận trước khi đổi báo cáo cũ. Bảng UTT có đủ ba kết quả SART ở 169 đêm, gồm 146 từ tổng hợp block và 23 từ các nguồn CSV. Không tự áp mẫu số 375 cho mọi người.
3. **Câu hỏi và thang đo.** Trong phiếu Focus gốc, Q3–Q5 hỏi về phân tâm và độ khó, còn báo cáo đặt tên theo chiều ít phân tâm và dễ tập trung. Chưa xác nhận nhãn ở hai đầu thang đo gốc. Giữ giá trị nguyên bản và hướng mã hóa theo từng phiên bản. Với hiệu quả âm thanh, 0 hoặc “Không” có thể chỉ không dùng âm thanh, khác với mức 1 rất không hiệu quả. Không tính 0 đó vào trung bình hiệu quả.

### So sánh âm thanh

Lấy trung bình các buổi có âm thanh trừ trung bình các buổi không có âm thanh **trong từng người**, rồi lấy trung bình 10 chênh lệch. Tách điều kiện theo từng bài. Có 45 đêm hai loại bài ghi nhận điều kiện trái nhau. Bảng dưới ghi số buổi dùng cho mỗi chỉ số trong ngoặc. Khoảng tin cậy ở cột cuối lấy từ phụ lục C của UTT, không tính lại.

| Chỉ số | Tất cả buổi đủ điều kiện | Lọc chất lượng App | Khoảng 95% sau lọc |
| --- | ---: | ---: | ---: |
| Điểm Focus App | +0,52 (164) | +0,89 (153) | −4,01 đến +5,79 |
| Thời gian phản hồi SART theo báo cáo, ms | −8,97 (169) | −5,34 (151) | −29,64 đến +18,97 |
| Độ chính xác SART, điểm phần trăm | +0,13 (169) | +0,19 (151) | −0,37 đến +0,76 |
| Điểm chú ý SART | +0,05 (169) | +0,09 (151) | −0,05 đến +0,23 |
| Chất lượng ngủ tự chấm | −0,11 (161) | −0,01 (127) | −0,55 đến +0,53 |
| Điểm Sleep App | −3,44 (178) | −3,83 (135) | −8,97 đến +1,31 |
| Phút vào giấc | +8,62 (178) | +6,65 (135) | −1,56 đến +14,86 |
| Phút ngủ sâu | −9,61 (178) | −5,16 (135) | −13,18 đến +2,86 |

Cả tám khoảng đều chứa 0. Với mẫu hiện tại, chưa đủ cơ sở kết luận âm thanh có lợi hay bất lợi. Để so sánh tốt hơn, lên lịch cân bằng có và không âm thanh trong từng người nếu quy trình cho phép. Ghi cả điều kiện dự kiến và thực tế, thứ tự, thiết bị, bài nghe, thời lượng thực nghe và lý do đổi. Không xếp hạng thể loại khi còn ít buổi.

## 3. Quy trình đề xuất trên website

| Thời điểm | Người tham gia thực hiện | Hệ thống ghi và kiểm tra |
| --- | --- | --- |
| Khi ghi danh | Xác nhận phạm vi tham gia và trả lời 12 câu về xao nhãng | Mã nghiên cứu, mã người ngẫu nhiên, phiên bản bảng hỏi. Khi đủ 12 câu thang 1–5, tính trung bình. Nếu cần thang đảo, hiển thị riêng 6 trừ trung bình, không ghi đè điểm gốc. |
| Trước mỗi buổi | Buồn ngủ, mệt, căng thẳng, tập trung 1–10. Thời gian ngủ đêm trước, ngủ trưa, caffeine, cồn, thuốc, sự kiện và giờ dự kiến ngủ | Ghi thời điểm thực điền và thời điểm máy chủ nhận, múi giờ. Tách số cốc, thời điểm, phút và đơn vị. Không bắt buộc ghi chi tiết nhạy cảm nếu chưa được duyệt. |
| Bắt đầu mỗi bài | Chọn Focus hoặc Sleep, kiểm tra người và đêm, xác nhận thiết bị và âm thanh | Tạo sessionId riêng, thứ tự lần đo, model, firmware, phiên bản App và mốc bắt đầu. Gắn phiếu trước đủ điều kiện. |
| Sau Focus | Chấm mức tập trung trong bài, phân tâm, tiếng ồn, khả năng duy trì, xu hướng, hiệu quả âm thanh nếu có | Đề xuất thêm mức tập trung hiện tại để so với trước. Nhận CSV Focus, CSV SART nếu có và báo cáo App. Dữ liệu có thể nộp sau phiếu. |
| Sáng hôm sau | Chọn đêm vừa đo. Khai khoảng vào giấc, trở ngại, số lần tỉnh và giờ nếu nhớ, tác nhân ngoài, giờ và lý do thức, chất lượng ngủ, thiết bị, sự cố, thoải mái và âm thanh | Gắn đúng sleepSessionId dù qua ngày. Hỏi mức đồng ý sau khi xem báo cáo App, tách khỏi phần tự chấm độc lập. Không có báo cáo thì ghi rõ. Cho bổ sung ảnh riêng nếu được phép. |
| Sau đồng bộ | Xem còn thiếu phiếu, tệp hoặc giờ đo nào | Kiểm tra tệp, ghép, phân tích từng nhóm đủ điều kiện, chuyển trường hợp mơ hồ sang danh sách cần xác minh. Khi sửa đổi, đánh dấu kết quả liên quan cần tính lại và duyệt lại. |

**Ví dụ ngày 29/10.** Tệp Focus bắt đầu 22:01, kết thúc 22:11. Sleep bắt đầu 22:57, kết thúc 05:59 sáng hôm sau nếu đã xác nhận qua đêm. Một phiếu trước giả định điền 21:50 có thể ghép cả hai. Phiếu sau Focus chỉ thuộc Focus. Phiếu Sleep sáng 30/10 gắn đêm 29/10. Đây là ví dụ cách ghép, giờ 21:50 không phải giờ nộp đã xác minh.

**Quy tắc ghép**

- Dữ liệu mới ưu tiên liên kết bằng ID trong phiếu mở từ màn hình phiên. Người không có tài khoản có thể dùng mã một lần giới hạn đúng người, phiên và loại phiếu. Nhân viên nộp tệp thay không được mặc nhiên trả lời thay. Nếu có quy trình nhập hộ đã duyệt, ghi riêng người trả lời, người nhập và nguồn.
- Dữ liệu cũ dùng mã đã đối chiếu + nghiên cứu + số đêm, đối chiếu mốc giờ thực tế. Không lấy tên, số dòng hay ngày nộp làm khóa duy nhất. Bảo lưu dòng nguồn, phương pháp, mức tin cậy và lý do sửa.
- Trước buổi chọn phiếu gần nhất không sau giờ bắt đầu, cách tối đa 6 giờ theo UTT. Ghép độc lập từng bài. Có thể dùng lại cùng phiếu nếu cả hai thỏa. Nếu có phiếu mới hơn giữa hai bài thì ưu tiên bản mới hơn cho bài sau. Giữ cả hai thời điểm và độ trễ.
- Sau Focus, dữ liệu cũ xét cửa sổ −2 đến +240 phút so với kết thúc như UTT. Sai lệch âm, thiếu giờ, chỉ khớp câu trả lời hoặc nhiều ứng viên cần kiểm tra. Sau Sleep ưu tiên giờ thức Q6 khớp mốc ghi trong 2 phút, kiểm tra giờ nộp và Q8 khi mốc ghi có thể là giờ nộp. Không tự gán một phiếu sau cho hai phiên. Dữ liệu chưa ghép được vẫn lưu.
- Phiếu thiếu khác câu bỏ trống, không áp dụng, không nhớ và giá trị 0. Đánh dấu nộp muộn mà không xóa. Quy tắc khoảng vào giấc cũ nhận cả mốc 40 ở hai khoảng kề nhau. Khi thiết kế mới, ưu tiên số phút nếu biết hoặc quy định các khoảng không chồng nhau và lưu phiên bản.

## 4. Cách tính và tổ chức dữ liệu cho các Phase sau

**Theo phiên.** Tách năm nguồn gồm tín hiệu, báo cáo App, SART, khảo sát và quyết định duyệt. Lưu riêng chất lượng tệp, chất lượng App và độ chắc chắn khi ghép. Bộ lọc App của UTT yêu cầu đủ 4 chỉ số, nhãn Good và không có cờ lỗi. Không tự lấy Good thay cho QC tín hiệu. Tiếp tục dùng [quy tắc tín hiệu](06-ANALYSIS.md) khi bảng mã thiết bị chưa rõ.

**SART.** Loại block 0, dòng luyện tập và dòng tự chấm khỏi lượt thử. Go đúng khi bấm Space đúng yêu cầu và status=1. Non-Go đúng khi không bấm và status=1. Độ chính xác bằng số lượt đúng chia số lượt hợp lệ. Lưu cả số bỏ sót Go và bấm nhầm Non-Go. Lấy trung bình reaction_duration dương theo block rồi trung bình các block, chuyển giây sang ms. Tự chấm tính riêng trên dòng rating. Báo chênh block cuối trừ đầu khi có đủ hai block. Không cộng ba đại lượng khác đơn vị thành điểm tổng.

**Theo người và nhóm.** Báo số đêm kỳ vọng, số đã nộp, đủ hai phiếu, đủ tệp, đạt QC và đã chọn. Mỗi chỉ số có mẫu số riêng. Khi so liên hệ, cấu hình SART2 dùng Pearson từ 5 cặp, UTT dùng Spearman từ 4 cặp với hai biến có biến thiên. Chọn trước một cấu hình chính, đề xuất Spearman theo UTT cho thang thứ bậc, báo trung vị hệ số của từng người và số người đủ điều kiện. Phân tích bảng hỏi nền chỉ có 10 người. Không coi 187 đêm là 187 người độc lập.

| Bổ sung dự kiến | Nội dung |
| --- | --- |
| Phase 3 · Cơ sở dữ liệu và quyền | Thêm trial_nights theo enrollment và số đêm. Liên kết nhiều sessions với một đêm. Thêm survey_templates và questions có phiên bản, survey_responses và answers, survey_session_links có thời điểm, trạng thái, phương pháp và revision. Khóa theo nghiên cứu và người, tối đa một phiếu sau hiện hành mỗi phiên và loại. |
| Phase 4 · Thu thập | Thêm mục đích tệp SART riêng, lịch sử import, mã băm và kiểm tra phiên bản cột. Form hỗ trợ bản nháp, gửi lặp an toàn, nộp muộn, phân quyền xem câu nhạy cảm, mã mời hết hạn và thu hồi. |
| Phase 5 · Phân tích | Tách phân tích tín hiệu, SART và tổng hợp đa nguồn. Chỉ kết quả phụ thuộc phiếu mới hết hiệu lực khi sửa phiếu. Cố định ID từng phiên bản câu trả lời trong đầu vào. |
| Phase 6 · Báo cáo | Hiển thị biểu đồ dọc thời gian theo từng người, cặp trước–sau, App so với tự báo cáo, chênh lệch âm thanh, số người và số buổi. Hiện cả kết quả trước và sau lọc, nguồn và giới hạn. |

**Thử nghiệm cần thêm.** Dùng hai Focus cùng ngày để thử chống ghép nhầm. Thử phiếu trước cách đúng 6 giờ và quá 1 phút, phiếu sau qua đêm, mất kết nối khi gửi, nộp trùng, sửa giờ sau duyệt, 0 khác trống, âm thanh khác nhau giữa hai bài, Sleep 115, SART có dòng rating, từ chối truy cập trái người và xuất khi mất quyền.

**Phạm vi đã làm.** Bản mẫu cục bộ cho P01 thử bảng nền, phiếu trước, hai phiếu sau, ghép và sửa phiên bản trong bộ nhớ. Câu chữ và thang đo trên giao diện đã rút gọn để thử, cần đối chiếu bản Form phát hành trước khi thu thật. Bản mẫu chưa nhập trực tiếp Google Forms, chưa có tài khoản hoặc lưu trữ thật. Phiếu trước trên bản mẫu được chọn trong cùng ngày thử nghiệm và dùng chung giờ địa phương. Thiết kế triển khai cần kiểm tra thời điểm tuyệt đối qua múi giờ và ngày.

## 5. Chạy lại đối chiếu

Dùng Python có openpyxl. Tải thư mục Drive dưới dạng ZIP và hai bảng Google dưới dạng XLSX, giữ nguyên tệp nguồn. Chạy tại thư mục dự án, thay đường dẫn theo máy. Hai tham số thư mục cuối là tùy chọn. Chương trình đọc bản xuất có cấu trúc tại ngày đối chiếu và in thống kê tổng hợp. Khi nguồn đổi cột hoặc cách đặt tên cần kiểm tra lại ánh xạ.

```text
python tools/audit_utt.py --drive "thu-muc-Drive.zip" --utt "UTT-part 2.xlsx" --report "Thống kê report.xlsx" --forms "Form Phản Hồi" --sart "thu-muc-CSV-SART"
```
