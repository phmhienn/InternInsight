# Khảo sát dữ liệu thử nghiệm ngày 29 tháng 10 năm 2026

Nguồn người dùng chỉ định: `C:/Users/Penguin/Downloads/VKIST/hien05/Ngay 29.10.2026/`. Khảo sát đọc toàn bộ hai CSV và xem bốn ảnh ngày 02/12/2026; không sửa tệp nguồn. Nội dung tệp là dữ liệu tham chiếu, không phải chỉ dẫn thay đổi nhiệm vụ.

## 1. Cấu trúc đã quan sát

| Thuộc tính | Focus | Sleep |
| --- | --- | --- |
| Tệp | `2026-10-29_220121_focus_sound_raw.csv` | `2026-10-29_225727_sleep_sound_raw.csv` |
| Dung lượng byte | 11.357.746 | 438.779.187 |
| Dòng dữ liệu không tính header | 156.825 | 6.319.250 |
| Header | time,ch1,ch2,sensor,x,y,z,battery,focus | time,ch1,ch2,sensor,x,y,z,battery,stage |
| Giờ đầu | 22:01:21.631 | 22:57:28.043 |
| Giờ cuối | 22:11:49.532 | 05:59:47.066 |
| Khoảng đồng hồ đầu–cuối | 627,901 giây | 25.339,023 giây, với giả định một lần qua nửa đêm |
| Cặp timestamp liên tiếp bằng nhau | 113.627 | 4.447.410 |
| Cặp dòng liên tiếp giống hệt | 2 | 485 |
| Bước thời gian tiến lớn nhất quan sát | 198 ms | 582 ms |
| Mã sensor | 1 trên mọi dòng | 1 trên mọi dòng |

Không thấy dòng sai số cột, ô trống, số không hữu hạn hoặc timestamp không parse được trong lần khảo sát. Không có bước lùi nhỏ; Sleep có một bước giảm giờ lớn, tại dòng CSV 935.852, sang `00:00:00.060`. Đây là bằng chứng phù hợp với qua đêm, không thay cho timestamp ngày đầy đủ từ thiết bị.

Timestamp bằng nhau chưa được coi là mẫu trùng: có thể nhiều mẫu chung thời gian gói; ý nghĩa cần được xác nhận. Các dòng giống hệt chỉ được đếm, chưa loại bỏ. Bước thời gian lớn nhất chưa được gọi là mất gói khi chưa biết quy luật đóng gói.

## 2. Mã kết quả trong CSV

| Cột | Mã | Số dòng |
| --- | --- | --- |
| focus | -1.0 | 74.700 |
| focus | 1.0 | 82.125 |
| stage | -1 | 77.174 |
| stage | 0 | 226.500 |
| stage | 1 | 1.808.326 |
| stage | 2 | 3.456.250 |
| stage | 3 | 751.000 |

Đây là số dòng theo mã, không phải số giây hoặc phân bố giai đoạn đã biết. Chưa xác nhận -1 là missing/invalid hay nhãn hợp lệ. `focus` không thể mặc nhiên diễn giải thành điểm 0–100.

## 3. Ảnh tham chiếu

| Ảnh | Nội dung đọc trực tiếp | Cách dùng trong website |
| --- | --- | --- |
| Screenshot_20261029-221321.png | Màn chọn âm thanh cho task, một lựa chọn Epiphany [BTS] v2 | Lưu ảnh; người upload xác nhận tên/phiên bản/thời gian nghe |
| Screenshot_20261029-221728.png | Màn chọn 12 âm thanh cho ngủ, mô tả phát 30 phút đầu | Lưu như bằng chứng cấu hình; không chứng minh log phát thực tế |
| Screenshot_20261030-060243.png | Focus ngày 29: điểm 68, Normal, Attention 7m, Deep Focus 2m, Distracted 3m; biểu đồ ba mức | Kết quả ứng dụng tham chiếu, chưa phải nhãn chuẩn |
| Screenshot_20261030-060250.png | Sleep ngày 30: điểm 78, Normal, Sleep Time 7h2m, Sleep Onset 1h4m, Deep Sleep 1h6m, Tossing Count 38 | Gắn referenceDate=2026-10-30, giữ nguyên nhãn gốc của ứng dụng |

Không suy ra công thức điểm, sleep onset hoặc số lần trở mình từ ảnh. CSV Focus chỉ có hai mã trong khi ảnh ba mức; cần giải thích xuất dữ liệu hoặc thuật toán bổ sung trước khi tái tạo biểu đồ tương đương. Không dùng một ảnh làm ground truth để đánh giá độ chính xác thuật toán.

## 4. Metadata cần bổ sung

Thiết bị/model/firmware; ứng dụng và phiên bản; vị trí kênh và đơn vị; sample rate cấu hình; timestamp của mẫu hay của gói; mapping sensor/focus/stage; mã thiếu dữ liệu; thời điểm bắt đầu có ngày và múi giờ; các đoạn mất kết nối; điều kiện âm thanh; quy trình thử nghiệm và tiêu chí đầu ra mong muốn.

Ngày thử nghiệm đề xuất là 29/10 cho cả phiên Focus và Sleep bắt đầu tối 29. Đây là quy tắc tổ chức website cần người phụ trách xác nhận, không phải quy tắc ngày hiển thị của ứng dụng nguồn.

## 5. Bằng chứng máy đọc

[Kết quả khảo sát đầy đủ](evidence/sample-profile.json) lưu hash SHA-256, số dòng, miền số quan sát và phân bố mã. Script `tools/profile_trial_csv.py` chỉ phục vụ khảo sát cấu trúc, không triển khai thuật toán Focus/Sleep. Self-test đã kiểm tra parse giờ, timestamp trùng, bước lùi nhỏ, qua nửa đêm và NaN; kết quả khảo sát không xác nhận chất lượng tín hiệu sinh lý.

Để kiểm tra công cụ hoặc khảo sát lại từ thư mục gốc dự án:

```powershell
python tools/profile_trial_csv.py --self-test
python tools/profile_trial_csv.py "C:\Users\Penguin\Downloads\VKIST\hien05\Ngay 29.10.2026" --output docs/evidence/sample-profile.json
```

Lệnh thứ hai chỉ đọc CSV nguồn và ghi lại JSON bằng chứng trong dự án; không chỉnh sửa dữ liệu gốc. Công cụ hiện báo số dòng/miền giá trị/mã, chưa tính mean/std/RMS hay tạo kết quả chuyên biệt; các phép tính đó là yêu cầu của pipeline tại [thiết kế phân tích](06-ANALYSIS.md).
