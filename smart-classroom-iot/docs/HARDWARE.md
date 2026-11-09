# Hardware – kiểm kê thiết bị mượn

> Tài liệu starter lưu để tham khảo lịch sử. Firmware và hướng dẫn hiện hành:
> [HARDWARE_SETUP.md](HARDWARE_SETUP.md), [PIN_MAPPING.md](PIN_MAPPING.md).
> Mô tả broadcast/no-ACK bên dưới đã được thay bằng unicast/ACK/queues.

Nguồn phần cứng thông báo tại phòng 301B9 và 812H6: YoloUNO và ESP32 relay 4 kênh; hoàn trả cuối ngày. **Không giả định** tất cả cảm biến trong ảnh nhãn kit đều có trong hộp hoặc tương thích.

## Phân vai (nếu mượn được 3 YoloUNO)

| Thiết bị | Firmware | Việc cần xác minh |
|---|---|---|
| YoloUNO #1 | `firmware/bridge` | USB/Serial; MAC ESP-NOW; cấp nguồn |
| YoloUNO #2 | `firmware/sensor_node` | Chân I2C / cảm biến thực; nguồn 3.3V |
| YoloUNO #3 | `firmware/actuator_node` | Chân LED/quạt, nguồn, mạch driver |
| ESP32 relay 4 kênh | *Chưa tích hợp trong base* | Model, firmware, điện áp, cách điều khiển |

**Cảnh báo:** Không đấu relay vào điện lưới 220V; không nối tải quạt/bơm trực tiếp vào GPIO. Chỉ dùng nguồn và driver được phòng lab cho phép. Trước khi nối cảm biến phải đối chiếu pinout YoloUNO của bộ mượn.

## Firmware hiện tại

- **Bridge**: ESP-NOW -> USB Serial JSON; USB Serial JSON -> ESP-NOW broadcast.
- **Sensor node**: dữ liệu **mô phỏng từ firmware** để kiểm thử đường truyền; chưa đọc cảm biến thực.
- **Actuator node**: nhận `setLed`/`setFan`; hiện chỉ giữ trạng thái logic; để `LED_PIN=-1` và `FAN_PIN=-1` nhằm tránh kích sai chân.
- Để demo phần cứng thật: điền đúng chân GPIO, thay đoạn mô phỏng bằng driver cảm biến tương ứng, thêm nguồn an toàn và ACK thực thi.

## ESP-NOW

Mỗi node chọn `WIFI_CHANNEL=1`, Wi-Fi ở chế độ STA, truyền broadcast. Thiết kế này dành cho lab, chưa có xác thực nguồn gói tin. Khi dùng thực tế, bổ sung danh sách MAC tin cậy, unicast, ACK, retry và kiểm soát độ dài gói.
