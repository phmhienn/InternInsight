# Use case và quy trình InternInsight

Các ca sử dụng áp dụng quyền và quy tắc trong [SRS](01-SRS.md). Sơ đồ dưới dùng Mermaid để có thể chỉnh sửa cùng tài liệu; đây là sơ đồ quan hệ tác nhân với chức năng, không phải ký pháp UML Use Case đầy đủ.

## 1. Tổng quan tác nhân

```mermaid
flowchart LR
  A[Quản trị viên] --> U1(Quản lý tài khoản và danh mục)
  A --> U2(Tạo đợt và danh sách tham gia)
  A --> U3(Phân công và duyệt hồ sơ)
  A --> U4(Công bố kết quả)
  S[Sinh viên] --> U5(Đăng ký và lập kế hoạch)
  S --> U6(Ghi nhật ký và gửi kết quả nhiệm vụ)
  S --> U7(Nộp báo cáo và phản hồi)
  C[Người hướng dẫn doanh nghiệp] --> U8(Xác nhận tiếp nhận)
  C --> U9(Giao việc và xác nhận nhật ký)
  C --> U10(Đánh giá năng lực)
  L[Giảng viên] --> U11(Duyệt kế hoạch và báo cáo)
  L --> U10
  L --> U12(Xét điều kiện hoàn thành)
  A --> U13(Xem phân tích và xuất báo cáo)
  L --> U13
  C --> U13
  S --> U13
```

## 2. Danh mục ca sử dụng

| ID | Tên | Tác nhân chính | Kết quả |
| --- | --- | --- | --- |
| UC-01 | Đăng nhập và quản lý phiên | Tất cả | Phiên hợp lệ trong vai trò được cấp |
| UC-02 | Cấp tài khoản và danh mục | Admin | Tài khoản, khoa/ngành/lớp, công ty sẵn sàng |
| UC-03 | Mở đợt thực tập | Admin | Cấu hình đóng băng và cho phép đăng ký |
| UC-04 | Đăng ký nơi thực tập | SV | Hồ sơ SUBMITTED |
| UC-05 | Xác nhận tiếp nhận | DN | Hồ sơ COMPANY_CONFIRMED hoặc RETURNED |
| UC-06 | Phân công và duyệt hồ sơ | Admin | Hồ sơ APPROVED |
| UC-07 | Lập và duyệt kế hoạch | SV, GV | Kế hoạch APPROVED, hồ sơ đủ điều kiện bắt đầu |
| UC-08 | Giao và hoàn thành nhiệm vụ | GV/DN, SV | Nhiệm vụ DONE được xác nhận |
| UC-09 | Ghi và xác nhận nhật ký | SV, DN | Nhật ký APPROVED được tính giờ |
| UC-10 | Nộp và duyệt báo cáo | SV, GV | Báo cáo APPROVED |
| UC-11 | Nộp đánh giá | GV, DN | Đánh giá SUBMITTED, điểm nguồn tính trên server |
| UC-12 | Xét và công bố kết quả | GV, Admin | Kết quả có phiên bản, SV xem được |
| UC-13 | Đính chính kết quả | Admin, người đánh giá, GV | Phiên bản công bố mới giữ lịch sử |
| UC-14 | Xem dashboard và cảnh báo | Tất cả | Chỉ số trong phạm vi quyền |
| UC-15 | Xuất báo cáo | Tất cả | Tệp theo định dạng, bộ lọc và phạm vi quyền |
| UC-16 | Gửi phản hồi môi trường | SV | Phản hồi có cấu trúc 1–5, không tính vào điểm |

## 3. Luồng đầu đến cuối

```mermaid
flowchart TD
  A[Admin tạo đợt và cấp tài khoản] --> B[Thêm danh sách SV và mở đăng ký]
  B --> C[SV gửi hồ sơ]
  C --> D{DN tiếp nhận?}
  D -->|Trả lại có lý do| C
  D -->|Xác nhận| E[Admin phân công GV và duyệt]
  E --> F[SV lập kế hoạch, GV duyệt]
  F --> G[Bắt đầu thực tập]
  G --> H[Nhiệm vụ, nhật ký, minh chứng]
  H --> I[DN xác nhận nhật ký, người giao duyệt nhiệm vụ]
  I --> J[SV nộp báo cáo, GV duyệt]
  J --> K[GV và DN nộp đánh giá]
  K --> L[Hệ thống tính điểm và kiểm tra điều kiện]
  L --> M[GV xét kết quả]
  M --> N[Admin công bố COMPLETED hoặc INCOMPLETE]
  N --> O[Dashboard và báo cáo tổng hợp]
```

Các nhánh nhật ký, nhiệm vụ và đánh giá có thể thực hiện song song trong thời gian thực tập. Sơ đồ thể hiện phụ thuộc chính, không bắt buộc hoàn tất mọi nhật ký mới được soạn báo cáo/đánh giá.

## 4. Đặc tả các ca trọng tâm

### UC-04 Đăng ký nơi thực tập

- Tiền điều kiện: SV hoạt động, thuộc danh sách đợt OPEN, còn thời hạn đăng ký.
- Luồng chính: chọn công ty đang hoạt động → chọn người hướng dẫn thuộc công ty → nhập vị trí, bộ phận, mục tiêu → lưu nháp → gửi hồ sơ → khóa nội dung chờ xác nhận → thông báo DN.
- Ngoại lệ: chưa có công ty trong danh mục thì yêu cầu admin tạo; không cho SV tự tạo công ty đã xác minh. Hồ sơ RETURNED được sửa/gửi lại trong hạn; admin có thể gia hạn đăng ký của cả đợt với lý do trước khi đóng đăng ký.
- Hậu điều kiện: một hồ sơ SUBMITTED, ghi thời gian gửi và audit log.

### UC-06 Phân công và duyệt hồ sơ

- Tiền điều kiện: DN đã xác nhận tiếp nhận; hồ sơ COMPANY_CONFIRMED.
- Luồng chính: admin phân công GV → xem kiểm tra trùng lịch và thông tin DN → phê duyệt trong giao dịch → chụp ngành/lớp và ghi lịch sử phân công → gửi thông báo SV/GV/DN.
- Ngoại lệ: trùng đợt hoặc người hướng dẫn không còn hoạt động: từ chối duyệt; trả lại phải có lý do. Hai admin thao tác đồng thời: trả 409 cho phiên bản cũ.
- Hậu điều kiện: APPROVED; chưa được ghi nhật ký cho đến khi bắt đầu ACTIVE.

### UC-09 Ghi và xác nhận nhật ký

- Tiền điều kiện: hồ sơ ACTIVE, đợt chưa đóng.
- Luồng chính: SV tạo ngày làm việc → nhập công việc/công nghệ/giờ/kết quả/khó khăn → gắn minh chứng hợp lệ nếu có → gửi → DN xem và xác nhận → server cộng giờ vào thống kê.
- Nhánh trả lại: DN ghi lý do → RETURNED → SV sửa → gửi lại → lưu từng quyết định trong audit log.
- Ngoại lệ: ngày trùng, tương lai, ngoài đợt, giờ sai hoặc tệp không READY: từ chối. Nhật ký APPROVED không sửa trực tiếp trong bản đầu.
- Hậu điều kiện: chỉ bản APPROVED ảnh hưởng giờ đã xác nhận.

### UC-11 Nộp đánh giá

- Tiền điều kiện: người đánh giá đúng vai trò và được phân công hiện tại, hồ sơ ACTIVE hoặc UNDER_REVIEW; đợt chưa đóng, trừ yêu cầu đính chính được cấp riêng.
- Luồng chính: tải bộ tiêu chí đúng nguồn/phiên bản → nhập điểm từng tiêu chí và nhận xét → lưu nháp → gửi → kiểm tra tổng trọng số, đủ điểm và thang điểm → tính và lưu điểm nguồn → khóa bản gửi.
- Ngoại lệ: tiêu chí không thuộc bộ hoặc client truyền `totalScore`: từ chối. Admin trả lại trước công bố hoặc mở đính chính sau công bố; lần gửi lại tạo revision mới.
- Hậu điều kiện: đánh giá SUBMITTED; SV chưa xem được khi chưa công bố.

### UC-12 Xét và công bố kết quả

- Tiền điều kiện: đã qua ngày kết thúc, đợt chưa CLOSED; hồ sơ ACTIVE và không còn nhật ký/nhiệm vụ/báo cáo chờ quyết định.
- Luồng chính: GV yêu cầu chuyển sang UNDER_REVIEW → hệ thống khóa thu thập dữ liệu → lấy snapshot điều kiện → GV kết luận COMPLETED/INCOMPLETE và ghi chú → admin xem snapshot và công bố → tính lại điều kiện/điểm trong cùng giao dịch → tạo result version → thông báo SV.
- Ngoại lệ: trước công bố, nếu phải bổ sung dữ liệu thì admin trả về ACTIVE có lý do; chỉ thực hiện khi đợt chưa đóng. COMPLETED không đủ điều kiện bị từ chối. INCOMPLETE có thể công bố khi thiếu đánh giá, với điểm `null` và các điều kiện thiếu được nêu rõ.
- Hậu điều kiện: kết quả bất biến, hồ sơ COMPLETED/INCOMPLETE; học kỳ chỉ đóng khi mọi hồ sơ đã có kết quả hoặc hủy.

### UC-13 Đính chính kết quả

- Tiền điều kiện: có kết quả đã công bố, admin nhập lý do và nguồn điểm cần sửa.
- Luồng chính: tạo correction OPEN tham chiếu kết quả hiện hành → người đánh giá được chỉ định sửa và gửi revision mới → GV xét lại → admin công bố result version kế tiếp và đóng correction.
- Ngoại lệ: mỗi hồ sơ chỉ có một correction OPEN; hủy correction giữ nguyên kết quả đang có hiệu lực. Không cho dùng correction sửa nhật ký/giờ/báo cáo.
- Hậu điều kiện: giữ nguyên mọi phiên bản cũ; kết quả mới trỏ đến revision đánh giá đã dùng.

## 5. Trạng thái và chuyển trạng thái

### Đợt thực tập

`DRAFT → OPEN → RUNNING → CLOSED`.

Admin mở/chuyển RUNNING/đóng đợt bằng thao tác tường minh; RUNNING không nhận hồ sơ mới. Các ngày cấu hình kiểm soát điều kiện độc lập với trạng thái. Không tự đóng bằng tác vụ lịch. Cấu hình điểm, lịch ngày làm việc và giờ yêu cầu bất biến từ OPEN; việc gia hạn hạn đăng ký chỉ được thực hiện trước ngày bắt đầu và khi còn OPEN.

### Hồ sơ thực tập

```mermaid
stateDiagram-v2
  [*] --> DRAFT
  DRAFT --> SUBMITTED: SV gửi
  SUBMITTED --> RETURNED: DN trả lại
  SUBMITTED --> COMPANY_CONFIRMED: DN tiếp nhận
  COMPANY_CONFIRMED --> RETURNED: Admin yêu cầu sửa
  RETURNED --> SUBMITTED: SV gửi lại
  COMPANY_CONFIRMED --> APPROVED: Admin duyệt
  APPROVED --> ACTIVE: SV bắt đầu sau duyệt kế hoạch
  ACTIVE --> UNDER_REVIEW: GV bắt đầu xét
  UNDER_REVIEW --> ACTIVE: Admin yêu cầu bổ sung
  UNDER_REVIEW --> COMPLETED: Admin công bố đủ điều kiện
  UNDER_REVIEW --> INCOMPLETE: Admin công bố chưa đạt
```

Admin có thể hủy từ mọi trạng thái trước COMPLETED/INCOMPLETE, phải có lý do; SV chỉ tự hủy DRAFT/RETURNED. CANCELED là trạng thái kết thúc và vẫn chiếm cặp sinh viên–đợt; không tự tạo hồ sơ thay thế. Thao tác bắt đầu cần đợt RUNNING, ngày hiện tại trong khoảng thực tập và kế hoạch APPROVED. Sau ngày kết thúc, ACTIVE vẫn được bổ sung dữ liệu quá khứ trước khi chuyển UNDER_REVIEW.

### Các tài nguyên con

| Tài nguyên | Chuyển trạng thái | Người quyết định |
| --- | --- | --- |
| Kế hoạch | DRAFT/RETURNED → SUBMITTED → APPROVED/RETURNED | SV gửi, GV duyệt/trả |
| Nhật ký | DRAFT/RETURNED → SUBMITTED → APPROVED/RETURNED | SV gửi, DN duyệt/trả |
| Nhiệm vụ | TODO → IN_PROGRESS → SUBMITTED → DONE/RETURNED; RETURNED → IN_PROGRESS | Người giao tạo, SV thực hiện, người giao duyệt/trả |
| Hủy nhiệm vụ | TODO/IN_PROGRESS/RETURNED → CANCELED | Người giao, có lý do |
| Báo cáo | DRAFT/RETURNED → SUBMITTED → APPROVED/RETURNED | SV gửi, GV duyệt/trả |
| Đánh giá | DRAFT → SUBMITTED; trả lại tạo revision DRAFT mới | Người đánh giá gửi, admin trả lại |

Không dùng PATCH `status` để bỏ qua quy trình. Mỗi chuyển trạng thái có endpoint riêng và kiểm tra tiền điều kiện, quyền, `version`; ghi dữ liệu và audit trong một giao dịch.
