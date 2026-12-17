# Demo GitHub Actions: Impact-Aware RTS-TCP trên Paho

Kho này là bản sao mã nguồn **Eclipse Paho Java** (giấy phép EPL 2.0 / EDL 1.0, xem `LICENSE`, `epl-v20`, `edl-v10`)
dùng để minh hoạ đồ án *"Nghiên cứu và ứng dụng học máy cho bài toán xếp độ ưu tiên cho các ca kiểm thử trong ngữ cảnh tích hợp liên tục"*.

Mỗi lần push, workflow `.github/workflows/ci.yml` chạy **hai job song song** để so sánh:

| Job | Làm gì |
|---|---|
| 1. Chạy toàn bộ test | Như CI gốc của Paho: chạy hết test của mqttv3 và mqttv5 |
| 2. Impact-Aware RTS-TCP | Lấy file bị sửa (`git diff`) → tìm file bị ảnh hưởng → chọn test liên quan hoặc vừa lỗi gần đây → xếp theo điểm Random Forest → chỉ chạy các test đó theo thứ tự |

Kết quả (số test được chọn, thứ tự, thời gian, lúc lỗi đầu tiên lộ ra) hiển thị ở trang tóm tắt của mỗi lần chạy trong tab **Actions**.

**Giới hạn của bản demo:** các test cần TLS (BasicSSLTest, SSLSessionResumptionTest, TLSHostnameVerificationTest) được bỏ ở cả hai job vì broker trên máy CI không bật TLS; một số test gửi nhận nhiều tin nhắn (SendReceiveAsyncTest, OfflineBufferingTest) đôi khi lỗi ngẫu nhiên do môi trường. Ngoài ra, quan hệ phụ thuộc (Understand), tỷ lệ lỗi gần đây và điểm Random Forest được tính sẵn tại build 763199594
(`impact_aware_rts/paho_763199594.json`), vì công cụ Understand không cài được trên máy chủ GitHub Actions.

Lịch sử commit của kho:
1. Mã nguồn Paho ngay trước build 763199594 + workflow demo.
2. Đúng thay đổi của build 763199594 (sửa `MqttWireMessage.java`, `MqttDataTypesTest.java`).
3. Một lỗi được cố ý đưa vào `MqttWireMessage.java` để quan sát lỗi được phát hiện sớm đến đâu.
