# Website thu thập và phân tích dữ liệu thử nghiệm

Website phục vụ người tham gia và nhân viên thử nghiệm: upload dữ liệu Focus/Sleep hằng ngày, kiểm tra chất lượng, phân tích nền, xem kết quả và so sánh các phiên/ngày. Thiết kế cập nhật ngày 03/12/2026.

Xem [bộ thiết kế hệ thống](docs/README.md), [SRS](docs/01-SRS.md) và [khảo sát dữ liệu mẫu](docs/00-SAMPLE-DATA.md).

Hiện dự án có tài liệu thiết kế và công cụ khảo sát CSV. API, giao diện, worker phân tích và công thức chấm điểm Focus/Sleep chưa được triển khai.

Kiểm tra nhanh công cụ khảo sát bằng `python tools/profile_trial_csv.py --self-test`. Cách đọc dữ liệu mẫu và vị trí bằng chứng được mô tả trong [khảo sát dữ liệu](docs/00-SAMPLE-DATA.md).
