# Quay demo phần cứng Smart Classroom (khoảng 9 phút)

## Cấu hình buổi quay

- Bridge: COM4, MAC A4:CB:8F:EB:2A:F0; nối USB với laptop chạy Gateway.
- Classroom: COM5 khi nạp, MAC A4:CB:8F:F2:16:BC; cấp nguồn riêng khi quay.
- DHT20 -> I2C2 (SDA GPIO11 / SCL GPIO12), ánh sáng analog -> A1-A0
  (SIG GPIO1), PIR Grove -> D4-D3 (SIG GPIO6).
- config.local.h: SENSOR_DEMO=0, ACTUATOR_DEMO=0, SENSOR_BENCH_MODE=0.
- LED thường D13 -> GPIO48 theo [sơ đồ OhStem](https://wiki.ohstem.vn/images/yolo_uno/yolo_uno_khoi_lenh/images/so_do_chan.jpg)
  và [ví dụ LED D13 của hãng](https://wiki.ohstem.vn/yolo_uno/arduino_yolo_uno/iot_yolouno).
  RGB/fan tắt vì chưa có phần cứng xác minh. LED_STARTUP_CHECK=1 nháy LED hai lần
  lúc boot, rồi tắt. Kiểm tra nhìn thấy nháy thực tế, không nhầm với LED nguồn.
  Nếu không thấy nháy, kiểm tra revision/pin/polarity trước khi quay điều khiển vật lý.

Hai bo cần có nguồn cùng lúc để demo ESP-NOW. Có thể dùng một dây để nạp lần lượt,
rồi cấp nguồn Classroom riêng. Không mở Serial Monitor COM4 cùng Gateway.

## Nạp lần lượt

Chạy trong thư mục smart-classroom-iot. Đóng monitor, kiểm tra COM thực tế; nếu Windows
đổi cổng, thay đúng cổng ở các lệnh. Không nạp nhầm vai trò lên bo còn lại.

~~~powershell
.\.venv-firmware\Scripts\pio.exe device list
.\.venv-firmware\Scripts\pio.exe run -d firmware/classroom_node -e classroom_node -t upload --upload-port COM5
.\.venv-firmware\Scripts\pio.exe run -d firmware/bridge -e bridge -t upload --upload-port COM4
~~~

Mỗi lệnh cần kết thúc SUCCESS. Hai lần nháy trên Classroom là kiểm tra LED lúc boot,
chưa phải bằng chứng điều khiển từ Gateway. Cấp nguồn cả hai, giữ Bridge nối laptop.

## Chạy Gateway và kiểm tra trước khi quay

Local trước (script luôn ép dùng phần cứng và tắt MQTT, kể cả .env bật MQTT):

~~~powershell
.\scripts\run_hardware_demo.ps1 -SerialPort COM4
~~~

Mở http://127.0.0.1:5000. Giữ terminal này chạy. Mở PowerShell thứ hai trong cùng
thư mục, sau khoảng 5 giây:

~~~powershell
.\.venv\Scripts\python.exe -B scripts/check_hardware_demo.py
~~~

Check chỉ đọc API, không gửi lệnh điều khiển. Nó yêu cầu Bridge connected, một node
Classroom online, simulated=false, demo_fields=[], đủ bốn số đo + LED, không stale.
READY là trạng thái phần mềm báo về; vẫn phải thử MANUAL -> bật/tắt LED, thấy LED
thật đổi và lịch sử lệnh success. RX/TX/RESULT trong terminal hỗ trợ đối chiếu seq,
command ID, nguồn lệnh và ACK.

SQLite: data/hardware-demo.sqlite3. Không xóa database cũ. Có thể tạo phiên quay mới
bằng -DatabasePath data/recording-take-02.sqlite3 để giữ lịch sử phiên trước.
Ngưỡng đã lưu trong database được giữ qua các lần chạy. Cài đặt baseline: 32 C,
75% và thời gian bật tối đa 600 giây. Dùng MANUAL khi thử LED cố định.

Sau khi có cấu hình CoreIOT, Ctrl+C dừng Gateway local rồi chạy:

~~~powershell
.\scripts\run_hardware_demo.ps1 -SerialPort COM4 -Cloud
~~~

Script lấy MQTT_HOST, MQTT_PORT, MQTT_TLS_ENABLED và MQTT_GATEWAY_TOKEN từ .env
hoặc môi trường. Không in token. -Cloud bật MQTT nhưng vẫn dùng hai bo thật.
Không chạy thêm một Gateway thứ hai trên cùng COM/database.

~~~powershell
.\.venv\Scripts\python.exe -B scripts/check_hardware_demo.py --cloud
~~~

MQTT connected chỉ xác nhận kết nối client; kiểm tra Gateway/child, dashboard, RPC,
RuleChain và thông báo trên tenant thực tế. Child thật là classroom-node-01, không
có SIM-; Bridge không tạo child thứ hai. Ngưỡng local và RuleChain cấu hình riêng.

## Các cảnh quay

| Thời gian | Cảnh và thao tác | Bằng chứng / tiêu chí |
|---|---|---|
| 0:00-0:35 | Giới thiệu đề tài, nhóm và chức năng | Tên thành viên thực tế |
| 0:35-1:20 | Chỉ hai bo, nguồn riêng Classroom, USB Bridge; show RX seq tăng | T06: đường đi ESP-NOW |
| 1:20-2:10 | Dashboard nhận DHT20; che/mở ánh sáng; di chuyển trước PIR | T10: dữ liệu thật, light ADC |
| 2:10-3:00 | MANUAL -> bật/tắt LED; quay LED thật và command success | T10: lệnh/ACK cùng ID |
| 3:00-4:00 | Hạ ngưỡng local dưới nhiệt độ thật (ví dụ 28 C); xem event, ack đọc, trả 32 C | N06: snapshot, lọc, acknowledged khác resolved, SQLite |
| 4:00-5:00 | CoreIOT Gateway, child, Latest Telemetry, attributes, template/profile và dashboard | T11/T15: chỉ quay khi đã chạy thật |
| 5:00-6:00 | Bật/tắt LED từ CoreIOT; đối chiếu RPC và origin=mqtt ở Gateway | T08: cloud -> node -> ACK -> cloud |
| 6:00-7:15 | Hạ ngưỡng thử RuleChain; alarm mới và thông báo đến kênh nhận | T12/T13: debug trace và thông báo thực nhận |
| 7:15-8:10 | Ngắt nguồn Classroom >15 giây; show offline; cấp lại nguồn, reconnect | T06/N06: lỗi và phục hồi |
| 8:10-9:00 | Log kiểm thử, GitHub/README, phân công, giới hạn và AI disclosure | Chỉ khẳng định phần đã demo |

Nếu cloud chưa xong, quay các cảnh local trước; không thay màn hình cloud bằng
mock. Đừng dùng scripts/run_demo.ps1: script đó chạy simulator. Không dùng nút mô
phỏng sự cố trong cảnh phần cứng thật.

Trong AUTO, nhiệt độ >ngưỡng bật LED (fan đang tắt khả năng), <=ngưỡng-1 C tắt.
AUTO này nằm ở Python, không thay cho RuleChain T12. Chọn MANUAL trước khi quay
điều khiển local/cloud để lệnh tự động không ghi đè thao tác.

Phần mềm không tự chứng minh LED vật lý, độ chính xác cảm biến, độ trễ/mất gói hay
điểm rubric. Ghi số liệu thực tế; lưu screenshot/log/video cho từng mục tự đánh giá.
