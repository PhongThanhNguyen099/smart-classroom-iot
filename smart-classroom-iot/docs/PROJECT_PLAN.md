> Historical starter audit. Current two-board architecture and completed migration:
> [TWO_NODE_MIGRATION.md](TWO_NODE_MIGRATION.md), [ARCHITECTURE.md](ARCHITECTURE.md).
> Historical roles below are superseded and are not current hardware requirements.

# Kế hoạch & mapping rubric

> Đây là đánh giá starter trước triển khai. Xem trạng thái hiện hành ở
> [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), [GRADING_MAPPING.md](GRADING_MAPPING.md)
> và [TEST_RESULTS.md](TEST_RESULTS.md). Các mục thiếu của starter bên dưới không
> còn đại diện cho toàn bộ mã hiện tại.

**Đề tài:** Smart Classroom – Multi-Node Intelligent Monitoring, Automation and Event Management using YoloUNO, ESP-NOW and CoreIOT.

| Mã | Điểm | Hiện trạng trong starter | Bước hoàn thành và bằng chứng |
|---|---:|---|---|
| T06 | 1.5 | Firmware ESP-NOW base | Thử 2+ YoloUNO, log packet, đo packet loss |
| T08 | 1.0 | Python Serial + MQTT, nhận lệnh hai chiều | Demo RPC CoreIOT tới node và phản hồi thực thi |
| T10 | 1.0 | Flask web app cơ bản | Thử giám sát và điều khiển thật |
| T11 | 1.0 | Chưa cấu hình trực tiếp CoreIOT | Templates + Dashboard + điều khiển từ xa |
| T12 | 1.0 | Chưa cấu hình RuleChain | RuleChain xử lý sự kiện thật |
| T13 | 0.5 | Cảnh báo **nội bộ** trong SQLite | Kênh gửi thông báo thật + bằng chứng |
| T15 | 2.0 | Gateway MQTT API code base | Child devices đồng bộ, hiển thị trong CoreIOT |
| **Tổng** | **8.0** | **Mục tiêu, không phải điểm đã đạt** | |
| N06 | +1 tối đa | Web app + SQLite events base | Phát hiện/lưu/tra cứu sự kiện rõ ràng, đủ tiêu chí giảng viên |
| T07 | +1 công nghệ dự phòng | Chưa làm | Tự triển khai web server ngay trên thiết bị |

**Báo cáo 2 điểm:** 6 phần như thông báo môn học; ít nhất 5 tài liệu tham khảo; Technology Element Self-Assessment Table và Task Assignment Table; video 5–10 phút; GitHub commit từng thành viên; khai báo mức độ dùng AI.

**Chia 3 người:** Embedded/ESP-NOW; Gateway/MQTT/Web app; CoreIOT/RuleChain/Testing.

**Thứ tự:** 1) kiểm kê hardware 2) chạy giả lập 3) ESP-NOW thật 4) USB Gateway 5) CoreIOT API 6) RPC/RuleChain 7) thông báo 8) đo đạc & báo cáo 9) bonus.

**Ghi chú điểm:** Rubric viết tổng 8 công nghệ + 2 báo cáo + bonus 1 nhưng đồng thời nói tối đa 10; xác minh cách cộng bonus với giảng viên.
