# Use case và trạng thái hệ thống thử nghiệm

## 1. Tác nhân và phạm vi

Người tham gia tự nộp dữ liệu của mình; nhân viên thao tác cho người được phân công theo các quyền upload/review/export; admin cấp tài khoản, quản lý nghiên cứu và cấu hình phương pháp. Worker là thành phần thực hiện tác vụ nền, không phải người được cấp quyền xem dữ liệu qua giao diện.

```mermaid
flowchart LR
  P[Người tham gia] --> C(Tạo phiên và khai báo điều kiện)
  S[Nhân viên thử nghiệm] --> C
  P --> U(Upload CSV và ảnh)
  S --> U
  P --> R(Xem QC và kết quả của mình)
  S --> R
  S --> V(Review và chọn kết quả)
  S --> E(So sánh và xuất theo quyền)
  P --> E
  A[Admin] --> M(Tài khoản, phân công và lịch)
  A --> F(Publish profile và chính sách)
  A --> Q(Cách ly dữ liệu và xem audit)
  A --> V
  U --> W(Check và Analyze tự động)
  W --> R
```

Sơ đồ Mermaid thể hiện quan hệ tác nhân–chức năng, không dùng ký pháp UML Use Case đầy đủ. Admin có thể hỗ trợ các thao tác theo quyền quản trị, vẫn chịu kiểm tra trạng thái và audit.

## 2. Danh mục ca sử dụng

| ID | Tên | Tác nhân chính | Kết quả |
| --- | --- | --- | --- |
| UC-01 | Đăng nhập và đổi mật khẩu | Tất cả | Phiên hợp lệ; khóa/đổi mật khẩu thu hồi phiên |
| UC-02 | Tạo người tham gia và phân công | Admin | Enrollment và quyền nhân viên rõ ràng |
| UC-03 | Thiết lập nghiên cứu và lịch ngày | Admin | Đợt RUNNING, số phiên kỳ vọng theo ngày/loại |
| UC-04 | Tạo phiên và metadata | Người tham gia/nhân viên | Session và revision đầu, uploader chưa bị nhầm với participant |
| UC-05 | Upload và tiếp tục khi mất mạng | Người tham gia/nhân viên | Object hoàn chỉnh, dataset VERIFYING và QC job |
| UC-06 | Bổ sung metadata hoặc bản CSV mới | Người tham gia/nhân viên | Input mới, giữ bản cũ và đánh dấu kết quả stale |
| UC-07 | Check data | Worker; người dùng yêu cầu lại | QC report có findings và capabilities |
| UC-08 | Analyze data và retry | Worker; người dùng có quyền | Metric/artifact theo phiên bản, không bịa chỉ số thiếu |
| UC-09 | Xem kết quả theo ngày/phiên | Người tham gia/nhân viên | Preview hoặc kết quả được chọn, ghi rõ review |
| UC-10 | So sánh phiên/ngày | Người có quyền xem | Chỉ số tương thích, dữ liệu thiếu tách biệt |
| UC-11 | Review và chọn kết quả | Nhân viên có quyền review/admin | Quyết định bất biến, selection chính thức |
| UC-12 | Xuất báo cáo | Người có quyền export | Tệp gắn runId và trạng thái review/historical |
| UC-13 | Thu hồi quyền và kiểm tra audit | Admin | Chặn truy cập mới, giữ lịch sử thao tác |
| UC-14 | Cấu hình và publish phương pháp | Admin | Profile PUBLISHED bất biến cho Focus/Sleep |
| UC-15 | Cách ly phiên gán sai người | Admin | Ngừng chia sẻ/xử lý phiên sai, tạo phiên đúng và upload lại |

## 3. Đặc tả các ca trọng tâm

### UC-04 Tạo phiên theo ngày

Tiền điều kiện: nghiên cứu RUNNING; participant có enrollment hoạt động; người thao tác có quyền upload. Người tham gia tự upload không được thay participantId sang người khác.

Luồng chính: chọn người/ngày → chọn FOCUS/SLEEP → khai giờ có ngày/múi giờ, thiết bị và âm thanh → kiểm tra end sau start nếu có đủ hai mốc → tạo session/revision. Cho thiếu thông số thiết bị chưa biết; hệ thống thể hiện rõ những metric sẽ chưa tính được.

Ngoại lệ: sai ngày theo tên tệp chỉ được cảnh báo để xác nhận, không tự đổi. Nhiều phiên cùng ngày hợp lệ; cần cảnh báo khoảng thời gian chồng nhau để tránh cộng trùng khi tổng hợp.

Hậu điều kiện: participant và người tạo tách biệt; experimentDate không phụ thuộc uploadedAt.

### UC-05 Upload CSV lớn

Tiền điều kiện: session không archived/quarantined, nghiên cứu RUNNING, user còn quyền upload; file và quota hợp lệ.

Luồng chính: initialize upload → cấp URL part → upload → server đối chiếu ListParts → complete → dataset VERIFYING → QC job. CSV đầu tiên được chọn cho phiên; các bản tiếp theo hiển thị là bản thay thế chưa chọn.

Ngoại lệ: mất mạng gọi GET upload rồi gửi tiếp part thiếu; complete lặp trả cùng tài nguyên; hết hạn abort và tạo upload mới; sai size/hash bị từ chối. Chọn lại file khi resume phải xác minh là cùng nội dung, không chỉ cùng tên. Quyền bị thu hồi trong lúc upload thì không cấp URL/complete mới.

Hậu điều kiện: input thô bất biến; “upload hoàn tất” chưa đồng nghĩa “QC đạt”.

### UC-07 Check data

Tiền điều kiện: object đã complete và có profile phù hợp. QC chạy tự động hoặc theo yêu cầu idempotent trên dataset/revision/profile cụ thể.

Luồng chính: worker claim lease → tính hash → parse stream → kiểm tra schema/số/thời gian/metadata/nhãn → ghi report và capabilities → tự enqueue ANALYSIS nếu không có lỗi chặn cấu trúc.

Ngoại lệ: thiếu mapping chỉ chặn metric nhãn; timestamp trùng không tự xóa; qua đêm cần đối chiếu metadata; parser lỗi không bỏ qua dòng im lặng. Lỗi dữ liệu trả QC BLOCKED và job SUCCEEDED vì đã kiểm tra thành công; lỗi hạ tầng làm job FAILED và có thể retry.

Hậu điều kiện: report gắn đúng input, có counts và ví dụ giới hạn; không dùng report cũ sau khi metadata đổi.

### UC-08 Analyze data

Tiền điều kiện: QC hoàn tất cho cùng dataset/revision/profile, dữ liệu toàn vẹn và có ít nhất nhóm chỉ số khả dụng. Profile đã PUBLISHED và pipeline tồn tại trong registry.

Luồng chính: phân tích theo chunk → sinh metric và artifacts rút gọn → ghi provenance → commit bằng lease token → SUCCEEDED. Metric thiếu đầu vào là NOT_COMPUTABLE, value=null và reasonCode.

Ngoại lệ: worker chết thì lease được thu hồi; retry lỗi hạ tầng tối đa theo policy; attempt cũ không commit được sau khi mất lease. Muốn phương pháp/config khác thì chọn profile version mới, không sửa một run đã hoàn tất.

Hậu điều kiện: kết quả xem được khi trình duyệt đã đóng/mở lại; chưa tự là kết quả được xác nhận.

### UC-11 Review và chọn kết quả

Tiền điều kiện: run ANALYSIS SUCCEEDED; nhân viên có canReview hoặc admin; session không quarantined.

Luồng chính: xem QC, metric không khả dụng, dataset/hash/revision/profile → ghi ACCEPTED hoặc REJECTED có lý do → nếu ACCEPTED và đúng input hiện hành thì chọn làm kết quả phiên → audit.

Ngoại lệ: version phiên thay đổi thì trả 409; ACCEPTED cũ bị REJECTED bằng quyết định mới làm selection không hợp lệ. Metadata/dataset mới không được ghi đè quyết định cũ; cần run/review mới. Không cho người tham gia tự xác nhận.

Hậu điều kiện: dashboard chính thức lấy selection hợp lệ; preview luôn có nhãn chưa xác nhận.

### UC-12 Xuất báo cáo

Tiền điều kiện: mọi run được yêu cầu nằm trong phạm vi user, SUCCEEDED; quyền export còn hiệu lực. Export chính thức cần selection/review hợp lệ; preview cần yêu cầu tường minh.

Luồng chính: chọn runId/format → chụp review/selection và label lịch sử → enqueue EXPORT → worker kiểm tra lại quyền → sinh CSV/XLSX/PDF → user tải qua API có kiểm tra quyền.

Ngoại lệ: một input bị mất quyền thì toàn bộ export bị từ chối, không xuất một phần im lặng. Nếu selection/review thay đổi trong khi job chờ, report giữ snapshot đã yêu cầu và ghi rõ thời điểm/trạng thái; không trình bày như kết quả hiện hành. Cách ly phiên chặn sinh/tải mọi export có chứa phiên đó.

Hậu điều kiện: report đối soát đúng run đã xem, không lấy ngầm “latest”.

## 4. Trạng thái upload

```mermaid
stateDiagram-v2
  [*] --> INITIATED
  INITIATED --> UPLOADING: Part đầu nhận thành công
  UPLOADING --> COMPLETING: API xác minh parts
  COMPLETING --> COMPLETED: Object và bản ghi đã đồng bộ
  INITIATED --> ABORTED: Người có quyền hủy
  UPLOADING --> ABORTED: Người có quyền hủy
  INITIATED --> EXPIRED: Quá hạn không hoạt động
  UPLOADING --> EXPIRED: Quá hạn không hoạt động
  COMPLETING --> FAILED: Lỗi không thể phục hồi
```

Reconciliation có thể hoàn tất một record COMPLETING khi storage đã complete nhưng API chưa commit DB. Không abort/xóa object COMPLETING nếu chưa xác định trạng thái thật. Tiến độ part được đọc từ storage; DB không suy đã upload chỉ từ lời client.

## 5. Trạng thái job và kết quả

```mermaid
stateDiagram-v2
  [*] --> QUEUED
  QUEUED --> RUNNING: Worker claim lease
  RUNNING --> SUCCEEDED: Commit kết quả
  RUNNING --> FAILED: Lỗi xử lý hoặc hết lượt retry
  RUNNING --> QUEUED: Lease hết và còn lượt retry
  FAILED --> QUEUED: Retry lỗi hạ tầng được phép
  QUEUED --> CANCELED: Hủy
  RUNNING --> CANCELED: Hủy, vô hiệu lease token
```

QC verdict PASS/WARN/BLOCKED khác job status. Run QC SUCCEEDED có thể mang verdict BLOCKED. Run ANALYSIS SUCCEEDED có thể chứa một số metric NOT_COMPUTABLE; báo cáo phải hiển thị lý do, không gọi đó là pipeline thất bại.

Review quyết định theo lịch sử append-only: UNREVIEWED → ACCEPTED/REJECTED, sau đó có thể thêm quyết định thay thế. Selection chỉ hợp lệ khi review mới nhất ACCEPTED, dataset/revision hiện hành khớp, session không archived/quarantined. Archive loại khỏi lịch/xu hướng hiện hành nhưng vẫn cho đọc lịch sử; quarantine chỉ admin xem và chặn mọi kênh chia sẻ cho participant/staff.

## 6. Các kiểm thử xuyên suốt khi triển khai

1. Participant tự upload Focus; nhân viên upload Sleep thay cùng người; lịch đúng người và ngày bắt đầu, kể cả qua đêm.
2. Ngắt mạng ở giữa file lớn rồi resume; complete hai lần chỉ có một dataset/run tương ứng.
3. QC cấu trúc hợp lệ nhưng thiếu mapping: tự có thống kê raw, score null kèm lý do.
4. Chọn CSV mới hoặc sửa giờ: run/review cũ giữ nguyên, selection stale, không trộn vào xu hướng mới.
5. Worker mất lease/retry: chỉ một attempt commit kết quả, artifacts không bị ghi đè.
6. Thu hồi assignment hoặc quarantine phiên: API, signal, reference, raw download và export đều chặn truy cập.
7. Review ACCEPTED rồi REJECTED: báo cáo hiện hành ngừng dùng selection; tệp lịch sử giữ nội dung và nhãn snapshot, tải lại vẫn kiểm tra quyền.

Xem quy tắc chi tiết trong [SRS](01-SRS.md) và định nghĩa metric trong [phân tích dữ liệu](06-ANALYSIS.md). Các kiểm thử trên là kế hoạch nghiệm thu, chưa là kết quả kiểm thử của website.
