# Phase 2 · Thiết kế website theo dõi thử nghiệm hằng ngày

> Tài liệu lưu theo phiên bản cũ. Từ [Phase 7](16-PHASE-7.md), website chỉ có Người tham gia và Quản trị viên. Quản trị viên đảm nhiệm việc nộp thay, duyệt và xuất báo cáo.

**Bản 14/12/2026 · Chờ nhóm duyệt.** Mở [PulseLab](../prototype/index.html) trên trình duyệt. Tên này dùng tạm. Bản mẫu chạy ngay từ thư mục, không cần cài thư viện. Có thể chạy `python -m http.server 8712 --bind 127.0.0.1 --directory prototype` từ gốc dự án và mở [trang cục bộ](http://127.0.0.1:8712/).

Ngày mô phỏng là 14/12/2026, có một nghiên cứu và dữ liệu minh họa. Dùng nút tên tài khoản góc phải để chuyển người dùng mà vẫn giữ phiên đo. **Khôi phục dữ liệu mẫu** hoặc tải lại trang để bắt đầu lại. Chỉ dùng dữ liệu giả. Chọn tệp trên máy chỉ kiểm tra tên và kích thước. Các số liệu, mã băm, tiến trình, đăng nhập và kiểm tra quyền trên màn hình đều được mô phỏng trong bộ nhớ. Bản mẫu không đọc nội dung CSV, không gửi tệp đi và không lưu lâu dài.

| Thiết kế | Sản phẩm để duyệt |
| --- | --- |
| TK-03, TK-04 | [11 nhóm chức năng](08-DESIGN-CHECKLIST.md), [bản mẫu](../prototype/index.html), sơ đồ điều hướng, hoạt động và trình tự bên dưới |
| TK-05 | [ERD](03-DATABASE.md), [26 bảng PostgreSQL](phase-2/schema.sql), [ca kiểm tra ràng buộc](phase-2/check.sql) |
| TK-06 | [OpenAPI 3.1](phase-2/openapi.yaml), [12 ví dụ](phase-2/examples.json) và [quy ước API](05-REST-API.md) |
| TK-07 | [Quy tắc phân tích](06-ANALYSIS.md), [CSV bốn hàng](phase-2/sleep-4.csv), [CSV thiếu ch2](phase-2/sleep-missing-ch2.csv) và [đáp án tính tay](09-TEST-PLAN.md) |
| TK-08, TK-09 | Mẫu CSV, XLSX, PDF ở mục Báo cáo, quy tắc nhóm ngày, phân quyền và quy trình vận hành bên dưới |
| TK-10 | [Biên bản KT-03 và KT-04](phase-2/verification.md), [chương trình đối chiếu](../tools/check_phase2.py), [40 ca kiểm thử](09-TEST-PLAN.md) |

## 1. Điều hướng và quyền

```mermaid
flowchart TD
    L[Đăng nhập] --> M{Mật khẩu tạm?}
    M -->|Có| C[Đổi mật khẩu và đăng nhập lại] --> L
    M -->|Không| R{Vai trò}
    R -->|P01| H[Lịch cá nhân]
    R -->|NV1 hoặc NV2| P[Người được giao] --> H
    R -->|Admin| A[Quản trị] --> H
    A --> G[Nghiên cứu, tài khoản, lịch, phân công, phương pháp, audit]
    H --> D[Ngày và danh sách phiên]
    D --> U[Tạo phiên hoặc nộp thay] --> F[Tệp CSV và ảnh]
    F --> Q[Kiểm tra chất lượng]
    D --> V[Chi tiết và lịch sử]
    Q --> V
    V --> T[Duyệt và chọn kết quả]
    V --> B[Báo cáo]
    V --> X[Cách ly]
    H --> S[So sánh]
```

| Hành động | P01 | NV1 | NV2 | Quản trị |
| --- | --- | --- | --- | --- |
| Lịch, chi tiết, QC, kết quả | P01 | P01, P03 | P01 | Toàn nghiên cứu |
| Tạo, sửa, nộp, thay CSV, ảnh, chạy lại | P01 | P01, P03 | Không | Có |
| Chấp nhận, từ chối và chọn kết quả | Không | Không | P01 | Có |
| Tải tệp, xuất kết quả | P01 | Không | P01 | Có trong phạm vi hợp lệ |
| Quản lý đợt, phân công, cấu hình, cách ly, nhật ký | Không | Không | Không | Có |

Đây là phân công mẫu. `canUpload`, `canReview`, `canExport` là ba quyền độc lập. P02 nằm ngoài phân công, P03 chưa có tài khoản. Người nộp lấy từ phiên đăng nhập. Người được đo lấy từ hồ sơ ghi danh. Danh sách và số đếm cũng áp dụng phạm vi này. Trong bản mẫu, NV1 bấm **Người tham gia**, chọn P03, rồi bấm **Tạo phiên đo**. NV2 chọn P01 để duyệt.

- Đợt DRAFT chưa nhận phiên. RUNNING cần phương pháp đã công bố theo loại. CLOSED dừng nộp, thay tệp và sửa hồ sơ. P chỉ xem và xuất, S có quyền nộp và quản trị có thể chạy lại dữ liệu cũ. Mở lại cần lý do.
- Ngày thử nghiệm do người nộp xác nhận. Phiên Sleep tối 29 đến sáng 30 gắn ngày 29 nếu chọn ngày bắt đầu. Ngày kết thúc, ngày trên ảnh và lúc nộp là ba mốc riêng. Chọn **Hôm sau** khi đo qua đêm. Cùng một ngày có thể có nhiều phiên cùng loại.
- Sai tài khoản hoặc hết hạn cần đăng nhập lại. HTTP 403 khi thấy tài nguyên nhưng thiếu quyền thao tác, 404 khi ngoài phạm vi. Gỡ dữ liệu cũ trên giao diện khi mất quyền. Không tiếp tục bằng URL cũ.

## 2. Nộp, xử lý và duyệt lại

```mermaid
flowchart TD
    P[Chọn người, ngày, loại, múi giờ và âm thanh] --> B{Đúng người?}
    B -->|Chưa gửi| P
    B -->|Sai sau khi gửi| X[Admin cách ly, hủy việc liên quan và tạo phiên đúng] --> P
    B -->|Đúng| U[Nộp và xác minh toàn vẹn]
    U --> H{Hash và cấu trúc}
    H -->|Hash trùng cùng phiên| D[Dùng lại CSV chuẩn]
    H -->|Lỗi toàn vẹn| R[Từ chối tệp và nộp lại] --> U
    H -->|Lỗi cấu trúc| F[QC bị chặn, chỉ dòng và cột] --> U
    H -->|Đạt hoặc cảnh báo| A[Phân tích nhóm đủ điều kiện]
    D --> A
    A --> V{Bản thay thế?}
    V -->|Có| K[Giữ bản cũ cho tới khi chọn CSV mới]
    K --> M[Hết hiệu lực lựa chọn cũ]
    V -->|Không| W[Xem kết quả chưa xác nhận]
    M --> W
    W --> T{Duyệt có lý do}
    T -->|Từ chối| E[Sửa thông tin hoặc nộp lại] --> U
    T -->|Chấp nhận| S[Chọn kết quả chính thức]
    S --> O[So sánh và xuất]
    S -->|Sửa thông tin| M
```

```mermaid
sequenceDiagram
    actor P as Người nộp
    participant UI as Trình duyệt
    participant API as API
    participant DB as PostgreSQL
    participant S as Kho riêng
    participant W as Worker
    P->>UI: Xác nhận đối tượng và tệp
    UI->>API: Tạo upload với khóa lặp
    API->>DB: Kiểm tra quyền và khóa theo người, đường dẫn, khóa lặp
    API->>S: Khởi tạo multipart
    API-->>UI: Upload ID và kích thước phần
    loop Tới khi đủ phần
        UI->>API: Xin URL cho tối đa 2 phần
        API-->>UI: URL ngắn hạn
        UI->>S: Gửi phần
        opt Mất mạng hoặc hết phiên
            UI->>API: Đăng nhập lại nếu cần, GET upload
            API->>S: Liệt kê phần thực nhận
            API-->>UI: Phần đã nhận hoặc từ chối nếu mất quyền
        end
    end
    alt Hủy trước khi ghép
        UI->>API: Abort kèm lý do
        API->>S: Hủy multipart
    else Hoàn tất
        UI->>API: Complete cùng khóa khi gửi lại
        API->>DB: Khóa upload, kiểm tra trạng thái và quyền
        API->>S: Đối chiếu kích thước và ghép một lần
        opt Mất phản hồi sau khi ghép
            API->>S: Đối chiếu object với upload đang COMPLETING
        end
        API->>DB: Ghi tệp, CSV VERIFYING, QC và kết quả khóa lặp
        API-->>UI: 202 kèm ID dữ liệu và QC
        W->>DB: Nhận tác vụ, cố định bộ đầu vào và lượt chạy
        W->>S: Đọc theo khối, xác minh hash
        W->>DB: Ghi kết quả QC hoặc liên kết CSV chuẩn
        alt BLOCKED
            DB-->>UI: Qua API trả vị trí lỗi và hướng sửa
        else Có nhóm được tính và bật tự chạy
            W->>DB: Nhận ANALYSIS theo đúng QC
            W->>S: Lưu đồ thị theo lượt chạy
            W->>DB: Kiểm tra lượt chạy, cách ly và công bố một lần
            UI->>API: Đọc kết quả theo runId
        end
    end
```

**Khi tệp hoặc tác vụ gặp lỗi**

| Trạng thái | Phản hồi và đường tiếp tục |
| --- | --- |
| Hết URL, ngắt mạng, 401 | Giữ ID và dấu nhận dạng tệp, xác thực lại, kiểm tra phần còn thiếu. Từ chối tệp chọn lại khác nội dung. Hết hạn cả lượt tải thì mở lượt mới. |
| Quá cỡ, loại sai, chưa đủ phần | 413, 415 hoặc 422. Chỉ rõ giới hạn, cho thay tệp hoặc gửi bù. Ảnh qua kiểm tra loại thực, kích thước và giải mã mới READY. Không chạy QC CSV cho ảnh. |
| Dữ liệu bị chặn | QC có thể SUCCEEDED với verdict BLOCKED. Giữ CSV toàn vẹn, báo số lỗi, cột, hàng mẫu và cách sửa. Không chạy ANALYSIS. |
| Thiếu thông tin thời gian, nhãn hoặc đơn vị | WARN kèm khả năng từng nhóm. Vẫn cho thống kê theo hàng nếu hợp lệ. Giữ thứ tự và timestamp trùng. Chưa có bảng mã và phương pháp thì điểm bằng null kèm lý do. |
| Chờ, đang chạy, hủy hoặc lỗi hạ tầng | Trong sản phẩm, đóng trình duyệt không ngắt tác vụ. Hủy vô hiệu lượt chạy. Chỉ thử lại FAILED do hạ tầng với cùng đầu vào. CANCELED cần yêu cầu chạy mới. |
| Xung đột khi chọn hoặc duyệt | 409, đọc lại phiên và xem thay đổi trước khi xác nhận lại. Không tự áp quyết định cũ lên bản mới. |
| Thu hồi, lưu trữ hoặc cách ly | Kiểm tra lại trước khi cấp URL, ghép, tạo báo cáo và tải. Lưu trữ chỉ cho đọc và xuất lịch sử hợp lệ. Cách ly ngừng chia sẻ mọi đầu vào liên quan. |

## 3. Giao dịch, dữ liệu và API

[DDL](phase-2/schema.sql) dùng PostgreSQL, UUID, date, timestamptz và JSONB. Chỉ chạy trên schema trống để kiểm chứng thiết kế. Migration có quản lý phiên bản thuộc Phase 3. [OpenAPI](phase-2/openapi.yaml) dùng đường dẫn tương đối `/api/v1`. Trong [bộ ví dụ](phase-2/examples.json), `id` thay cho tham số đường dẫn, `actor` chọn phiên thử, `key` là tiêu đề Idempotency-Key. Chỉ `body` gửi qua JSON. Không dùng các mã mẫu làm thông tin xác thực.

1. Tạo UUID của phiên và revision trước khi ghi. Chèn cả hai trong một giao dịch. Khóa ngoại hoãn đến COMMIT bảo đảm revision thuộc phiên. Không giới hạn một phiên mỗi ngày. Dùng `version` cho sửa đổi đồng thời. Máy chủ kiểm tra múi giờ, thứ tự mốc giờ, vai trò liên kết và lịch không trùng.
2. Đường dẫn lưu khóa lặp gồm cả ID tài nguyên. Kiểm tra quyền trước khi đọc lại. Cùng khóa và cùng nội dung trả cùng ID. Nội dung khác trả 409. Đề xuất giữ 24 giờ. Với COMPLETING, đối chiếu object trước khi thử tiếp. Tạo CSV, QC và phản hồi trong một giao dịch. Khóa dòng phiên để cấp số bản. Hash chỉ chống trùng trong một phiên.
3. Mỗi lượt QC hoặc ANALYSIS xác định duy nhất theo loại, CSV chuẩn, revision, phương pháp, phiên bản mã và QC phụ thuộc. Khi hai lượt xác minh trùng nhau, giữ một bản chuẩn, liên kết bản kia và dùng lại kết quả tương ứng. Gửi lại cùng đầu vào không tạo thêm kết quả. Nếu hủy rồi chủ động chạy mới, cấp thế hệ yêu cầu mới có truy vết.
4. Worker nhận việc bằng `FOR UPDATE SKIP LOCKED` trong giao dịch ngắn. Đề xuất hạn giữ 90 giây, cập nhật mỗi 30 giây, tối đa 3 lượt tự động cho lỗi hạ tầng. Kiểm tra lại trạng thái, chủ giữ, số lượt, hạn và cách ly ngay trước COMMIT. Tệp tạm của lượt thua không được công bố.
5. Dịch vụ khóa phiên và kiểm tra version khi duyệt hoặc chọn. Yêu cầu ANALYSIS thành công, QC phù hợp, bản chọn đúng CSV và revision. Chọn chính thức cần quyết định mới nhất ACCEPTED. Ghi quyết định hoặc lựa chọn mới và tăng version trong cùng giao dịch. Giữ lịch sử sau khi từ chối hoặc đổi đầu vào. Không dùng bản cũ cho xu hướng hiện hành.
6. Báo cáo cố định danh sách runId, người yêu cầu, chế độ, định dạng, quyết định, lựa chọn và thời điểm. Kiểm tra quyền của **mọi** đầu vào khi tạo, khi xử lý và khi tải. Mất một quyền thì dừng toàn bộ. Khóa phiên và hủy tác vụ đang chờ hoặc chạy, kể cả export liên quan, khi cách ly. Giữ nhật ký.

## 4. Biểu đồ và mẫu báo cáo

- **Tổng quan** đếm số phiên trong 7 ngày đến ngày chọn. Lịch hiển thị loại đã nộp, tách trạng thái QC và duyệt. Khi chưa có lịch, không kết luận thiếu phiên. Biểu đồ 7 hoặc 14 ngày chỉ dùng các kết quả đã chọn còn hiệu lực của phiên bản phương pháp đang hiển thị. Trục ngang theo ngày thử nghiệm, trục đứng là RMS ch1 theo đơn vị gốc chưa xác nhận. Trung bình không trọng số trên từng phiên hợp lệ cùng loại và ngày. Không nội suy ngày thiếu.
- **Chi tiết** hiển thị số hàng, RMS ch1/ch2, phân bố mã gốc, trích đoạn tín hiệu theo chỉ số mẫu, lý do thiếu điểm và ảnh tham chiếu riêng. Dữ liệu thật dùng tối đa 5.000 khoảng mỗi kênh, mỗi khoảng trả min, max và mean. Không tính chỉ số trên dữ liệu rút gọn. Khi chưa biết thời lượng hợp lệ, độ bao phủ để trống.
- **So sánh** tách Focus và Sleep, chọn âm thanh, phương pháp và chỉ số. Mỗi thanh là một phiên, ghi số phiên mỗi nhóm. Không gộp các đơn vị hay phương pháp khác nhau. Giá trị 0 hiện đúng 0, thiếu dùng dấu —. Cảnh báo chồng giờ trước khi gộp. Chỉ tính tổng thời gian trên hợp các đoạn đủ thông tin.
- **Báo cáo** mở từ chi tiết hoặc danh sách báo cáo. Bản mẫu hỗ trợ tải CSV giả lập, xem cách bố trí XLSX và in mẫu PDF bằng trình duyệt. Dịch vụ xuất tệp thật thuộc Phase 6.

| Chế độ | Cách mở trong bản mẫu | Nhãn và dữ liệu |
| --- | --- | --- |
| Xem trước | Mở Focus ngày 14/12 rồi chọn Báo cáo | Chưa xác nhận. Không có lựa chọn chính thức thì không cho xuất hiện hành. |
| Hiện hành | Mở Focus ngày 13/12, chọn Báo cáo | Đã duyệt và đang được chọn. Gắn đúng bản CSV, revision và phương pháp. |
| Lịch sử | Sửa model của phiên ngày 13/12, ghi lý do, lưu, mở r1 trong lịch sử rồi chọn Báo cáo | Từng được chọn, đánh dấu lịch sử. Bản mới phải được duyệt lại. |

Mỗi chế độ dùng cùng tập chỉ số cho cả ba định dạng. CSV UTF-8 có một dòng mỗi chỉ số, cột mã người, ngày, loại, mã chạy, trạng thái, QC, SHA-256, mã chỉ số, giá trị, đơn vị và lý do. XLSX có hai trang **Chỉ số** và **Nguồn và giới hạn**. PDF có nhãn chế độ, khối thông tin phiên, thống kê và giới hạn. Tệp triển khai sẽ ghi thêm thời điểm chụp, các ID nguồn đầy đủ, số mẫu dùng và loại trừ, phương pháp, phiên bản và quyết định mới nhất. Giữ giá trị số gốc, chỉ làm tròn khi hiển thị. Trường văn bản từ người dùng phải xuất dưới dạng văn bản thuần.

## 5. Môi trường thử và vận hành

```mermaid
flowchart LR
    UI[Trình duyệt] -->|HTTPS cùng nguồn| G[Reverse proxy]
    G --> WEB[Giao diện tĩnh]
    G --> API[FastAPI]
    UI -->|PUT phần có thời hạn| O[Kho tệp riêng]
    API --> O
    API --> D[(PostgreSQL)]
    W[Worker tách tiến trình] --> D
    W --> O
    D --> B[Bản sao lưu cô lập]
    O --> B
```

| Thành phần | Phạm vi và giới hạn đề xuất |
| --- | --- |
| Trình duyệt | Chỉ nhận URL cho đúng phần, hạn 10 phút. Tối đa 2 phần song song, 16 MiB mỗi phần trừ phần cuối. Lượt tải hết hạn sau 24 giờ. |
| API | Kiểm tra cookie, CSRF, Origin, quyền và trạng thái. CSV UTF-8 tối đa 1 GiB, ảnh JPG/PNG tối đa 10 MiB và 24 triệu pixel. Danh sách tối đa 100 mục mỗi trang. Không trả khóa nội bộ hay tên người thật trong đường dẫn. |
| Worker | Đọc đúng object đã cấp, ghi kết quả và artifact theo lượt. Không cấp quyền quản trị người dùng. Đọc tuần tự, giới hạn ví dụ lỗi, không thu toàn bộ CSV vào RAM. |
| Kho tệp | `raw/{sessionId}/{fileId}`, `reference/{sessionId}/{fileId}`, `artifact/{runId}/{attempt}/{fileId}`, `export/{exportId}/{fileId}`. Tất cả đều riêng tư, tách object khỏi tên gốc. Đối chiếu bản mồ côi trước khi dọn. |
| Cơ sở dữ liệu | Tài khoản chạy ứng dụng tách khỏi tài khoản migration. Giữ ID, trạng thái, hash, bộ chỉ số và nhật ký. Không ghi cookie, mật khẩu, nội dung CSV hoặc URL có chữ ký vào log. |

**Mốc thử đề xuất, chưa đo.** Dùng máy thử 4 vCPU, 8 GiB RAM, SSD trống 30 GiB và một worker để có số đo ban đầu. Ghi cấu hình thật khi chạy. KT-36 đo p95 theo từng API lịch, danh sách và chi tiết với 20 người đồng thời, làm nóng 1 phút và đo 5 phút cả khi rảnh lẫn đang xử lý Sleep. Mục tiêu dưới 1 giây. KT-37 chạy Sleep 6.319.250 hàng ba lần độc lập, theo dõi thời gian, RAM đỉnh mục tiêu dưới 1 GiB mỗi tác vụ và số byte trả về.

**Sao lưu và khôi phục.** Trước khi mở thử, người vận hành tạo bản sao PostgreSQL cùng danh sách phiên bản object và hash ở cùng mốc, mã hóa và lưu tách quyền. Đề xuất sao lưu hằng ngày cho môi trường thử. Khi phục hồi, dừng ghi, khôi phục vào môi trường cô lập, kiểm tra khóa ngoại, đối chiếu số lượng và SHA-256, thử phân quyền, mở một kết quả và tái tạo một báo cáo. Ghi thời gian khôi phục và mức mất dữ liệu theo KT-38. Không chuyển người dùng sang bản lỗi.

**Trước khi dùng dữ liệu thật.** Chủ nhiệm nghiên cứu xác nhận phạm vi đồng ý, ai được xem và xuất, thời hạn lưu cho dữ liệu gốc, kết quả, nhật ký và bản sao lưu. Đơn vị quản lý dữ liệu duyệt yêu cầu xóa và xác nhận cách xử lý ngoại lệ. Quản trị kỹ thuật cách ly trước, dừng chia sẻ, đối chiếu các tệp dẫn xuất và báo cáo, thực hiện xóa theo quyết định đã duyệt và ghi bằng chứng tối thiểu. Khi phục hồi phải đối chiếu các yêu cầu xóa trước khi mở lại. Các thời hạn và người phê duyệt cụ thể vẫn chờ đơn vị phụ trách xác nhận.
