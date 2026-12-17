# Demo GitHub Actions: Impact-Aware RTS-TCP trên Paho

Kho này là bản sao mã nguồn **Eclipse Paho Java** (giấy phép EPL 2.0 / EDL 1.0, xem `LICENSE`, `epl-v20`, `edl-v10`)
kèm hệ thống của đồ án *"Nghiên cứu và ứng dụng học máy cho bài toán xếp độ ưu tiên cho các ca kiểm thử trong ngữ cảnh tích hợp liên tục"*.

Luồng: **Thay đổi mã nguồn → Phân tích ảnh hưởng → Lựa chọn ca kiểm thử → Xếp độ ưu tiên → Thực thi kiểm thử**

Mỗi lần push, workflow `.github/workflows/so_sanh.yml` chạy **ba job song song** trên cùng commit:

| Job | Làm gì |
|---|---|
| 1. Quy trình hiện tại | Như CI gốc của Paho: chạy toàn bộ ca kiểm thử theo thứ tự cố định |
| 2. Chế độ nhanh | `git diff` lấy file bị sửa → tìm file bị ảnh hưởng → chọn ca liên quan hoặc vừa lỗi gần đây (IMP+REC) → xếp theo điểm Random Forest → chỉ chạy các ca đó |
| 3. Chế độ đầy đủ | Chạy đủ mọi ca kiểm thử, theo cách xếp do ONLINE chọn (cách có APFDc tốt nhất ở các build trước) |

Quy tắc chọn và xếp lấy trực tiếp từ code của hệ thống (`impact_aware_rts/rts_eval.py`, `ia_extensions.py`, `ia_prioritize.py`);
`impact_aware_rts/tich_hop_ci/chon_test.py` chỉ tính các đặc trưng từ commit rồi gọi các hàm đó.
Kết quả (thứ tự chạy, thời gian, lúc lỗi đầu tiên lộ ra) hiển thị ở trang tóm tắt của mỗi lần chạy trong tab **Actions**.

**Giới hạn của bản demo:**
- Quan hệ phụ thuộc (Understand), tỷ lệ lỗi gần đây, điểm Random Forest và cách xếp ONLINE được tính sẵn tại build 763199594
  (`impact_aware_rts/tich_hop_ci/paho_763199594.json`), vì Understand không cài được trên máy chủ GitHub Actions.
- Các test cần TLS (BasicSSLTest, SSLSessionResumptionTest, TLSHostnameVerificationTest) được bỏ ở cả ba job vì broker trên máy CI không bật TLS.
- Một số test gửi nhận nhiều tin nhắn (SendReceiveAsyncTest, OfflineBufferingTest) đôi khi lỗi ngẫu nhiên do môi trường.

Mã nguồn hệ thống được cập nhật từ dự án đồ án bằng `impact_aware_rts/tich_hop_ci/cap_nhat_kho_demo.sh`.

Lịch sử commit chính của kho:
1. Mã nguồn Paho ngay trước build 763199594.
2. Đúng thay đổi của build 763199594 (sửa `MqttWireMessage.java`, `MqttDataTypesTest.java`).
3. Một lỗi được cố ý đưa vào `MqttWireMessage.java` để quan sát lỗi được phát hiện sớm đến đâu ở mỗi job.
