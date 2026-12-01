# Smart Classroom IoT — 2 YoloUNO

HCMUT · 3 sinh viên · ESP32-S3 / ESP-NOW / Python / CoreIOT.
Dự án dùng **đúng 2 bo**: `bridge-node-01` nối USB và `classroom-node-01`
gộp cảm biến + LED/RGB + ACK. Bridge là hạ tầng, không tạo child giả trên cloud.
Không cần relay hay mua thêm phần cứng. **Mặc định mô phỏng; phần cứng và CoreIOT thật chưa được xác minh.**

## Chạy mô phỏng trên Windows

Chạy trong thư mục `smart-classroom-iot` (thư mục chứa README), Python 3.10+:

```powershell
py -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env  # Chỉ lần đầu; không ghi đè cấu hình đang dùng.
$env:PYTHONPATH = 'gateway'
.venv/Scripts/python.exe -m smart_classroom.main
```

Mở http://127.0.0.1:5000 hoặc chạy `./scripts/run_demo.ps1` (ép mô phỏng, tắt MQTT).
Dashboard có **một node gộp**, đồng thời giám sát môi trường và điều khiển.
Trạng thái Bridge nằm trong `/api/status`, có thể thử mất Bridge hoặc Classroom Node
ở Cài đặt. Không có node phần cứng thứ ba.
Linux/macOS: dùng `.venv/bin/python`, `cp .env.example .env` và
`PYTHONPATH=gateway .venv/bin/python -m smart_classroom.main`.
`requirements-tested.txt` ghi môi trường kiểm thử trước migration; không khóa firmware.

## Chức năng được giữ

- NDJSON v1 tối đa 250 byte, seq/uptime, nhãn mô phỏng, kiểm tra kiểu và giới hạn số đo.
- Lệnh `setLed`, `setFan`, `setMode`; thêm `setRgb [r,g,b]`. Một lệnh đang chờ/node,
  retry cùng ID, ACK đúng ID/đích/trạng thái, timeout và lịch sử SQLite.
- N06: nhiệt/ẩm cao, offline/reconnect, timeout, command_failed, sai trạng thái,
  quá thời gian bật, device_error; hysteresis, snapshot, lọc, xác nhận đọc và giải quyết điều kiện.
- Dashboard giữ 5 màn hình và API Flask cũ; đồ thị, cài đặt ngưỡng lưu bền.
  Khả năng phần cứng/demo được báo theo từng chức năng; số đo cũ được gắn nhãn.
- MQTT Gateway API: một child `classroom-node-01` (demo laptop:
  `SIM-classroom-node-01`), telemetry/attributes, PUBACK, reconnect, RPC trả kết quả ACK.
- Firmware: hai target, MAC allowlist unicast, receive queue, retry, heartbeat,
  cache 32 command IDs, I/O tắt mặc định; đọc SHT31 theo hai bước, không delay chờ chuyển đổi.

## API và tương thích

| Endpoint | Ví dụ / công dụng |
|---|---|
| `GET /api/state`, `/api/status` | Một combined node; Bridge là hạ tầng trong status |
| `POST /api/command` | `{"device":"classroom-node-01","method":"setLed","value":true}` → 202 + ID |
| `GET /api/commands/<id>`, `/api/commands` | pending/success/rejected/failed/timeout/interrupted |
| `GET /api/history?device=classroom-node-01&limit=300` | Dữ liệu nhận UTC, tăng dần |
| `GET /api/events?device=classroom-node-01&kind=temperature_high` | Lọc N06; POST `/api/events/<id>/ack` xác nhận đọc |
| `GET, POST /api/settings` | temp_alert_c / humidity_alert_pct / max_runtime_s |
| `POST /api/simulation` | `{"device":"bridge-node-01","offline":true}` hoặc Classroom ID / `{"drop_ack":true}` |

`Room-A` và `Room-B` còn được nhận như **bí danh đầu vào lệnh local và điều khiển mô phỏng**,
đều về cùng Classroom Node. Không tạo hai bản sao trong state/cloud. Firmware cũ phải nạp lại;
widget cloud cần đổi đích. Lịch sử SQLite cũ giữ nguyên ID, truy vấn bằng ID cũ khi cần.
Chi tiết: [TWO_NODE_INTEGRATION_CONTRACT.md](docs/TWO_NODE_INTEGRATION_CONTRACT.md).

AUTO là chính sách Gateway dùng nhiệt độ của cùng node: bật khi >ngưỡng, tắt khi
<=ngưỡng−1 °C. Ưu tiên quạt nếu có, nếu không dùng LED. Chỉ chạy khi có khả năng tương ứng;
số đo demo không điều khiển đầu ra thật, kể cả node mixed. Lệnh thủ công trong AUTO có thể
bị ghi đè ở lần đo kế tiếp; chọn MANUAL để giữ. Mất Gateway: automation dừng, node giữ trạng thái cuối.

## Firmware và phần cứng thật

Quay demo hai bo với cảm biến thật và LED D13: xem [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).
Sau khi nạp đúng firmware, dùng `./scripts/run_hardware_demo.ps1 -SerialPort COM4`
(local), thêm `-Cloud` khi .env đã có cấu hình CoreIOT. Kiểm tra trước khi quay bằng
`.venv/Scripts/python.exe -B scripts/check_hardware_demo.py` (thêm `--cloud` để kiểm tra MQTT).

Đo DHT20 + ánh sáng analog + PIR bằng **một bo Classroom và một dây USB**:
xem [SENSOR_BENCH.md](docs/SENSOR_BENCH.md). Chế độ này in số đo qua Serial Monitor;
đặt `SENSOR_BENCH_MODE=0` và nạp lại Classroom trước khi chạy Gateway qua Bridge.

1. Xác minh đúng bo, onboard LED thường hay RGB, chân và điện áp tại
   [PIN_MAPPING.md](docs/PIN_MAPPING.md). Không suy GPIO từ nhãn D13.
2. Cài PlatformIO theo [PLATFORMIO_BUILD.md](docs/PLATFORMIO_BUILD.md); core **3.0.7** và
   ArduinoJson **7.2.1** được tải tự động. Copy `firmware/common/config.local.example.h`
   thành `config.local.h`, cấu hình **BRIDGE_MAC_BYTES** và **CLASSROOM_MAC_BYTES**.
3. Chạy `./scripts/build_firmware.ps1`, hoặc build riêng bằng
   `pio run -d firmware/bridge` và `pio run -d firmware/classroom_node`.
   Hai project dùng board/variant `yolo_uno` từ nguồn OhStem, USB CDC và Serial 115200.
   Hướng dẫn upload/monitor Windows nằm trong [PLATFORMIO_BUILD.md](docs/PLATFORMIO_BUILD.md).
4. Sau khi xác minh onboard LED: đặt cờ LED_PIN_VERIFIED hoặc RGB_LED_VERIFIED và đúng pin,
   ACTUATOR_DEMO=0. RGB WS2812 dùng driver có trong core 3.0.7, không cần thư viện ngoài.
   Không có sensor: SENSOR_DEMO=0, giữ driver/pin tắt; node vẫn heartbeat + LED.
   SENSOR_DEMO=1 tạo số đo demo có nhãn, không thay thế chứng cứ cảm biến thật.
5. Đặt `SIMULATION_MODE=false`, `SERIAL_PORT=COMx`, database riêng `data/hardware.sqlite3`,
   đóng Serial Monitor và chạy Gateway. Chi tiết nạp/MAC/test tại [HARDWARE_SETUP.md](docs/HARDWARE_SETUP.md).
6. Cấu hình MQTT theo [COREIOT_SETUP.md](docs/COREIOT_SETUP.md), kiểm chứng cloud LED RPC → ACK.

## Kiểm thử và tài liệu

```powershell
.venv/Scripts/python.exe -B -m pytest -q
.venv/Scripts/python.exe -B scripts/smoke_demo.py
node --check web/static/app.js
```

[Kiến trúc](docs/ARCHITECTURE.md) · [Giao thức](docs/COMMUNICATION_PROTOCOL.md) ·
[Checklist migration](docs/TWO_NODE_MIGRATION.md) · [Kết quả](docs/TEST_RESULTS.md) ·
[MQTT](docs/GATEWAY_MQTT_API.md) · [RuleChain](docs/RULECHAIN_SETUP.md) ·
[Rubric](docs/GRADING_MAPPING.md) · [Demo](docs/DEMO_SCRIPT.md).

Flask chỉ bind localhost, chưa đăng nhập; một Gateway process. SQLite chưa tự xoay vòng,
MQTT không replay toàn bộ dữ liệu offline. ACK xác nhận phần mềm node đã áp dụng lệnh,
không đo phản hồi vật lý của tải. Không dùng 220 V, không điều khiển tải dòng lớn trực tiếp GPIO.
Hai firmware đã build bằng PlatformIO với board/variant từ OhStem; vẫn cần nạp và kiểm thử
hai bo thật, đối chiếu flash/PSRAM và pinout. Không tuyên bố đạt điểm từ mock hoặc compile.
