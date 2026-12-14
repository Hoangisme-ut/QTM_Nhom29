# Data Flow Diagram — Level 1

```mermaid
flowchart LR
  Analyst[Admin / SOC Analyst] -->|Lệnh chạy kịch bản| Simulator
  Simulator[Simulator] -->|Event mô phỏng · is_simulated=true| Collector[Event Collector]
  Collector -->|Sự kiện đã kiểm tra schema| Store[(PostgreSQL · Event Store)]
  Collector -->|Sự kiện hợp lệ| Engine[Detection Engine]
  Engine -->|Kết quả luật · severity · incident| Incident[(Incident Store)]
  Engine -->|Cảnh báo / tín hiệu realtime| SOC[SOC Dashboard]
  Engine -->|Yêu cầu phản ứng theo policy| IR[Incident Response]
  IR -->|Cập nhật trạng thái cách ly trong lab| Devices[(Lab Device State)]
  IR -->|Incident + thiết bị đã containment| Recovery[Recovery]
  Backup[(Backup Snapshot Store)] -->|Snapshot ảo đã xác minh| Recovery
  Analyst -->|Chọn snapshot và phê duyệt| Recovery
  Recovery -->|Trạng thái file ảo phục hồi + audit| Store
  Recovery -->|Kết quả phục hồi| Incident
  SOC -. WebSocket .-> Analyst
```
