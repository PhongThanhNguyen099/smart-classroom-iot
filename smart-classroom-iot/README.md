# Smart Classroom IoT

HCMUT · 3 sinh viên · ESP32-S3 YoloUNO / ESP-NOW / Python / CoreIOT.
Triển khai phần mềm cho giám sát, điều khiển có ACK và ghi nhận sự kiện phòng học.
**Chế độ mặc định là mô phỏng. Chưa xác minh ESP-NOW, cảm biến, CoreIOT hoặc thông báo thật.**

## Chạy trên Windows PowerShell

Tất cả lệnh bên dưới chạy trong thư mục có README này (`smart-classroom-iot`),
không phải thư mục giải nén cha. Python 3.10+; đã kiểm thử Python 3.14.7.

```powershell
py -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
$env:PYTHONPATH = 'gateway'
.venv/Scripts/python.exe -m smart_classroom.main
```

Mở http://127.0.0.1:5000. Hai node `Room-A` (sensor) / `Room-B` (actuator)
được gắn nhãn mô phỏng. Dừng bằng Ctrl+C. Không cần kích hoạt venv.
Hoặc chạy `./scripts/run_demo.ps1`; script ép mô phỏng và tắt MQTT.
Không ghi đè `.env` đã cấu hình; chỉ sao chép lần đầu.
Để tái lập đúng bộ phiên bản đã kiểm thử, cài `requirements-tested.txt` thay cho
requirements-dev.txt. Các tệp requirements chính cho phép bản vá tương thích.

Linux/macOS: `python3 -m venv .venv`, `.venv/bin/pip install -r requirements-dev.txt`,
`cp .env.example .env`, `PYTHONPATH=gateway .venv/bin/python -m smart_classroom.main`.

## Tính năng

- NDJSON v1, tối đa 250 byte/gói; xác thực kiểu dữ liệu, khoảng đo, ID và provenance.
- Serial chỉ tự chọn cổng khi có đúng một ứng viên; reconnect và loại bỏ dòng quá dài.
- Commands có ID, retry cùng ID, ACK khớp thiết bị/trạng thái, timeout và lịch sử SQLite.
  HTTP 202 chỉ xác nhận tiếp nhận. Không đồng nhất telemetry với ACK.
- 7 nhóm sự kiện: nhiệt/ẩm cao, offline/reconnect, timeout, sai trạng thái, quá thời gian bật;
  hysteresis, chống trùng, xác nhận đọc, tự giải quyết khi điều kiện hết.
- Dashboard 5 trang: tổng quan, quản lý thiết bị/LED/quạt/AUTO, biểu đồ SQLite,
  lịch sử có bộ lọc/snapshot và cài đặt ngưỡng lưu bền.
- Mô phỏng xác định; thử mất node, kết nối lại, bỏ ACK ngay trong Cài đặt.
- MQTT Gateway API: child connect/PUBACK, telemetry riêng, attributes, disconnect,
  reconnect và RPC trả kết quả thực thi; tên cloud demo có tiền tố `SIM-`.
- Firmware chung: unicast MAC allowlist, receive queue, retry, heartbeat, command cache;
  GPIO tắt mặc định. Driver SHT31/ADC/motion tùy chọn, chỉ bật sau khi xác minh module.

## Kiểm thử

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/smoke_demo.py
node --check web/static/app.js
```

Các kiểm thử dùng MQTT/Serial mock và simulator, không liên hệ CoreIOT.
Kết quả và giới hạn trong [TEST_RESULTS.md](docs/TEST_RESULTS.md).
Không có Arduino CLI/PlatformIO trong máy thực thi; firmware chưa được compile ở đây.

## Cấu hình thật

1. Kiểm kê bo/mô-đun và pinout theo [HARDWARE_SETUP.md](docs/HARDWARE_SETUP.md),
   [PIN_MAPPING.md](docs/PIN_MAPPING.md). Không cần mua linh kiện; không dùng 220 V.
2. Cài core ESP32 **3.0.7**, ArduinoJson **7.2.1**. Điền MAC vào bản local của cấu hình,
   chạy staging/build, nạp đúng vai trò. Không mặc định GPIO YoloUNO.
3. Đặt `SIMULATION_MODE=false`, `SERIAL_PORT=COMx`, `SERIAL_BAUDRATE=115200` trong `.env`;
   dùng database riêng như `data/hardware.sqlite3`. Đóng Serial Monitor, khởi động Gateway.
4. Đặt `SENSOR_DEMO=0` sau khi có driver/pin xác minh. Nếu không có cảm biến hợp lệ,
   node chỉ gửi heartbeat. Actuator còn GPIO chưa cấu hình vẫn được ghi nhãn mô phỏng.
5. Kết nối CoreIOT theo [COREIOT_SETUP.md](docs/COREIOT_SETUP.md): host/port/TLS/token Gateway,
   bật `MQTT_ENABLED=true`. Demo cloud cần thêm `MQTT_ALLOW_SIMULATION=true`.

## API

| Endpoint | Công dụng |
|---|---|
| `GET /api/state`, `/api/status` | Node và trạng thái Gateway, không lộ token |
| `POST /api/command` | `{"device":"Room-B","method":"setLed","value":true}` → 202 + command ID |
| `GET /api/commands/<id>`, `/api/commands` | pending/success/rejected/failed/timeout/interrupted |
| `GET /api/history?device=Room-A&limit=300&since=<ISO UTC>` | Dữ liệu tăng dần theo thời gian nhận |
| `GET /api/events?device=Room-A&kind=temperature_high&severity=warning` | Lọc sự kiện |
| `POST /api/events/<id>/ack` | Xác nhận đã đọc, không xóa điều kiện |
| `GET, POST /api/settings` | temp_alert_c / humidity_alert_pct / max_runtime_s |
| `POST /api/simulation` | `{"device":"Room-A","offline":true}` hoặc `{"drop_ack":true}` |

AUTO: chính sách Gateway dùng Room-A điều khiển quạt Room-B với hysteresis 1 °C.
Manual có thể gửi lệnh trong AUTO, nhưng lần đo sau có thể ghi đè quạt; chọn MANUAL
để giữ điều khiển thủ công. Mất Gateway không còn automation; node giữ trạng thái cuối.
AUTO không dùng số đo mô phỏng để điều khiển node đã cấu hình hoàn toàn vật lý.
Đây là mô hình lab tải thấp áp, không phải hệ điều khiển an toàn.

## Tài liệu và phạm vi xác minh

[Kiến trúc](docs/ARCHITECTURE.md) · [Giao thức](docs/COMMUNICATION_PROTOCOL.md) ·
[MQTT API](docs/GATEWAY_MQTT_API.md) · [RuleChain/notifications](docs/RULECHAIN_SETUP.md) ·
[Test plan](docs/TEST_PLAN.md) · [Demo](docs/DEMO_SCRIPT.md) ·
[Rubric/TODO](docs/GRADING_MAPPING.md) · [Khung báo cáo](docs/REPORT_OUTLINE.md).

Web bind localhost, chưa có đăng nhập; không mở public. `.env`, cấu hình MAC local,
database và build artifacts bị ignore. SQLite chưa tự xoay vòng dữ liệu; sao lưu khi
Gateway dừng và chủ động quản lý dung lượng khi chạy dài. MQTT không replay toàn bộ
lịch sử offline lên cloud; dữ liệu cục bộ vẫn lưu. ACK chỉ chứng minh phần mềm node đã
áp dụng GPIO/trạng thái, chưa có cảm biến xác nhận quạt quay. Không tuyên bố đạt điểm
hoặc hoàn tất T06/T11/T12/T13/T15 khi chưa có bằng chứng thật.
