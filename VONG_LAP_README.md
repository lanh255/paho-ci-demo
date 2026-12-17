# Nhánh `vong-lap`: vòng lặp khép kín của Impact-Aware RTS-TCP trên Paho

Nhánh này bắt đầu từ commit 240f82f8 của Eclipse Paho Java (thời điểm cuối của bộ dữ liệu),
sau đó lần lượt **phát lại các commit thật** của Paho (nhánh `develop`, 2022–2024) và một số **lỗi cố ý**.

Mỗi commit đi qua workflow `.github/workflows/vong_lap.yml`:

| Job | Chạy ở đâu | Làm gì |
|---|---|---|
| 1. Bộ não – dự đoán | máy có Understand (self-hosted) | Chỉ biết các build trước: Understand phân tích commit, tính đặc trưng TCP-CI, Random Forest chấm điểm, chọn (chế độ nhanh) và xếp (chế độ đầy đủ) |
| 2. Quy trình hiện tại | GitHub | Chạy toàn bộ ca kiểm thử, gom kết quả từng ca |
| 3. Chế độ nhanh | GitHub | Chỉ chạy các ca được chọn, theo thứ tự đã xếp |
| 4. Chế độ đầy đủ | GitHub | Chạy đủ ca kiểm thử theo thứ tự mới |
| 5. Bộ não – học thêm | máy có Understand | Ghi kết quả thật vào lịch sử; commit sau học từ lịch sử mới |

Bộ não (Understand, TCP-CI, Random Forest, `rts_eval.py`, `ia_extensions.py`) nằm trong dự án đồ án trên máy có Understand;
nhánh này chỉ chứa các script chạy test cần cho máy GitHub.

Giới hạn: các test cần TLS được bỏ vì broker trên máy CI không bật TLS; một số test gửi nhận nhiều tin nhắn đôi khi lỗi ngẫu nhiên do môi trường.

Chọn chế độ: mặc định chạy cả ba để so sánh (`ca-ba`); ghi `[nhanh]` hoặc `[day-du]` trong nội dung commit,
hoặc bấm **Run workflow** trên tab Actions và chọn trong danh sách.
