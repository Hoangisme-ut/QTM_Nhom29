# Use Case Diagram

```mermaid
flowchart LR
  analyst[Admin / SOC Analyst]
  sim[Hệ thống Simulator]
  backup[Hệ thống Backup]

  subgraph lab[RansomShield Lab]
    network((Quản lý mạng))
    run((Chạy mô phỏng))
    detect((Phát hiện sự cố))
    isolate((Cô lập thiết bị))
    recover((Phục hồi dữ liệu))
  end

  analyst --> network
  analyst --> run
  analyst --> detect
  analyst --> isolate
  analyst --> recover
  sim --> run
  sim --> detect
  backup --> recover
  run -. tạo sự kiện .-> detect
  detect -. chính sách phản ứng .-> isolate
  isolate -. containment hoàn tất .-> recover
```
