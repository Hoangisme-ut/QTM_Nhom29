# API RansomShield Lab

Base URL mặc định là `http://127.0.0.1:8000`. Mở [Swagger UI](http://127.0.0.1:8000/docs) để gọi thử 15 thao tác REST. Mọi response thành công trả HTTP 200 và JSON. Đăng nhập trả token mẫu cố định. Các thao tác trên thiết bị, file và phiên trả xác nhận mẫu, vì vậy GET kế tiếp vẫn đọc cùng bộ fixture.

## Danh mục endpoint

Cột cuối dùng ví dụ một phần tử cho các danh sách. Hai payload dài có ví dụ đầy đủ ngay sau bảng. Các path chứa `{id}` nhận mã thiết bị như `PC-01`.

| Method | Path | Request | Response mẫu |
|---|---|---|---|
| POST | `/api/auth/login` | `{"username":"admin","password":"demo"}` | `{"access_token":"ransomshield-sample-token","token_type":"bearer"}` |
| GET | `/api/devices` | — | `[{"device_id":"PC-01","name":"PC-01","ip_address":"192.168.10.10","zone":"USER_NETWORK","status":"ONLINE"}]` |
| POST | `/api/devices/{id}/isolate` | Path `id=PC-01` | `{"device_id":"PC-01","status":"ISOLATED"}` |
| POST | `/api/devices/{id}/release` | Path `id=PC-01` | `{"device_id":"PC-01","status":"ONLINE"}` |
| GET | `/api/network/topology` | — | JSON topology bên dưới |
| GET | `/api/scenarios` | — | `[{"scenario_id":"SC01","name":"Hoạt động mạng bình thường","purpose":"Xây dựng baseline"}]` |
| POST | `/api/simulation/start` | `{"scenario_id":"SC04","defense_level":3}` | `{"simulation_id":"SIM-001","scenario_id":"SC04","defense_level":3,"status":"RUNNING"}` |
| POST | `/api/simulation/stop` | `{"simulation_id":"SIM-001"}` | `{"simulation_id":"SIM-001","status":"STOPPED"}` |
| POST | `/api/simulation/reset` | — | `{"status":"RESET"}` |
| POST | `/api/events` | JSON event bên dưới | `{"event_id":"EVT-00001","status":"ACCEPTED"}` |
| GET | `/api/alerts` | — | `[{"alert_id":"ALT-001","event_id":"EVT-00003","device_id":"PC-01","message":"File mồi ghi nhận thay đổi mô phỏng","risk_score":85,"severity":"CRITICAL"}]` |
| GET | `/api/incidents` | — | `[{"incident_id":"INC-001","simulation_id":"SIM-001","device_id":"PC-01","title":"Thay đổi file mồi trên PC-01","status":"OPEN","risk_score":85,"severity":"CRITICAL"}]` |
| POST | `/api/backups` | `{"file_id":"FILE-001"}` | `{"backup_id":"BKP-001","file_id":"FILE-001","status":"AVAILABLE"}` |
| POST | `/api/recovery/restore` | `{"backup_id":"BKP-001"}` | `{"backup_id":"BKP-001","file_id":"FILE-001","status":"RESTORED"}` |
| GET | `/api/reports/metrics` | — | JSON metrics bên dưới |
| WS | `/ws/events` | Client mở kết nối | Ba JSON event cùng cấu trúc mục 10.1 |

### Event

```json
{
  "event_id": "EVT-00001",
  "simulation_id": "SIM-001",
  "device_id": "PC-01",
  "source_ip": "192.168.10.10",
  "event_type": "FILE_CHANGE_SIMULATED",
  "timestamp": "2026-12-12T00:00:00Z",
  "file_id": "FILE-001",
  "zone": "USER_NETWORK",
  "is_simulated": true
}
```

`timestamp` phải có múi giờ. `file_id` có thể là null hoặc vắng mặt. `is_simulated` nhận true. Trường ngoài hợp đồng, gồm nhãn đánh giá, bị từ chối với HTTP 422. API trả 404 khi mã thiết bị, kịch bản, phiên dừng, file cần backup hoặc bản sao cần restore nằm ngoài danh mục mẫu hỗ trợ. Endpoint backup minh họa file FILE-001.

### Topology

```json
{
  "zones": [
    {
      "zone": "USER_NETWORK",
      "vlan_id": 10,
      "subnet": "192.168.10.0/24"
    },
    {
      "zone": "SERVER_NETWORK",
      "vlan_id": 20,
      "subnet": "192.168.20.0/24"
    },
    {
      "zone": "BACKUP_NETWORK",
      "vlan_id": 30,
      "subnet": "192.168.30.0/24"
    },
    {
      "zone": "QUARANTINE",
      "vlan_id": 40,
      "subnet": "192.168.40.0/24"
    },
    {
      "zone": "ADMIN_NETWORK",
      "vlan_id": 50,
      "subnet": "192.168.50.0/24"
    }
  ],
  "devices": [
    {
      "device_id": "PC-01",
      "name": "PC-01",
      "ip_address": "192.168.10.10",
      "zone": "USER_NETWORK",
      "status": "ONLINE"
    },
    {
      "device_id": "PC-02",
      "name": "PC-02",
      "ip_address": "192.168.10.11",
      "zone": "USER_NETWORK",
      "status": "ONLINE"
    },
    {
      "device_id": "FILE-SRV",
      "name": "File Server",
      "ip_address": "192.168.20.10",
      "zone": "SERVER_NETWORK",
      "status": "ONLINE"
    },
    {
      "device_id": "SEC-SRV",
      "name": "Security Server",
      "ip_address": "192.168.20.20",
      "zone": "SERVER_NETWORK",
      "status": "ONLINE"
    },
    {
      "device_id": "BACKUP-SRV",
      "name": "Backup Server",
      "ip_address": "192.168.30.10",
      "zone": "BACKUP_NETWORK",
      "status": "ONLINE"
    },
    {
      "device_id": "ADMIN-PC",
      "name": "Admin PC",
      "ip_address": "192.168.50.10",
      "zone": "ADMIN_NETWORK",
      "status": "ONLINE"
    }
  ],
  "gateway": "FIREWALL",
  "links": [
    {
      "source": "PC-01",
      "destination": "FIREWALL"
    },
    {
      "source": "PC-02",
      "destination": "FIREWALL"
    },
    {
      "source": "FILE-SRV",
      "destination": "FIREWALL"
    },
    {
      "source": "SEC-SRV",
      "destination": "FIREWALL"
    },
    {
      "source": "BACKUP-SRV",
      "destination": "FIREWALL"
    },
    {
      "source": "ADMIN-PC",
      "destination": "FIREWALL"
    }
  ]
}
```

Liên kết trong fixture nối thiết bị với gateway logic FIREWALL. Danh mục lưu sáu thiết bị có IP ở mục 2.1 và năm vùng VLAN. PC-03 chỉ xuất hiện trong sơ đồ minh họa mục 7.1.

### Metrics

```json
{
  "is_sample": true,
  "note": "không phải kết quả đo thực tế",
  "detection_rate_pct": 95,
  "false_positive_rate_pct": 3,
  "mttd_seconds": 1.2,
  "mttc_seconds": 2,
  "mttr_seconds": 8,
  "data_protection_rate_pct": 98,
  "recovery_rate_pct": 99,
  "network_impact_devices": 1,
  "cpu_overhead_pct": 4,
  "ram_overhead_mib": 32
}
```

Hậu tố `_pct` là phần trăm, `_seconds` là giây, `_devices` là số thiết bị và `_mib` là MiB. Đây là dữ liệu mẫu dùng để kiểm tra hợp đồng API.

## WebSocket

Kết nối `ws://127.0.0.1:8000/ws/events`. Server gửi event đầu ngay sau handshake, rồi gửi EVT-00002 và EVT-00003 cách nhau một giây. Mỗi message là một text frame JSON theo ví dụ event. Client chỉ cần mở kết nối và đọc. Sau event cuối, server giữ kết nối đến khi client đóng. Client có thể gửi text hoặc binary và server bỏ qua nội dung. Mở kết nối mới để nhận lại ba event. Swagger chỉ liệt kê REST.

## Kiểm tra vận hành

`GET /health` chạy `SELECT 1` trên PostgreSQL. HTTP 200 với `{"status":"ok"}` xác nhận API truy cập được database. HTTP 503 báo database chưa sẵn sàng. Route vận hành này nằm ngoài danh mục trên.
