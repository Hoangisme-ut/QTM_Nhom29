# Network Topology

```mermaid
flowchart TB
  Internet((Mạng ngoài / giả lập)) --- FW[Firewall]
  FW --- CS[Core Switch]

  subgraph V50[VLAN 50 · Admin · 192.168.50.0/24]
    Admin[Admin PC · 192.168.50.10]
  end
  subgraph V10[VLAN 10 · User · 192.168.10.0/24]
    PC01[PC-01 · 192.168.10.10]
    PC02[PC-02 · 192.168.10.11]
  end
  subgraph V20[VLAN 20 · Server · 192.168.20.0/24]
    FS[File Server · 192.168.20.10]
    SIEM[Security Server / API · 192.168.20.20]
  end
  subgraph V30[VLAN 30 · Backup · 192.168.30.0/24]
    BS[Backup Server · 192.168.30.10]
  end
  subgraph V40[VLAN 40 · Quarantine · 192.168.40.0/24]
    QZ[Vùng cách ly thiết bị]
  end

  CS --- Admin
  CS --- PC01
  CS --- PC02
  CS --- FS
  CS --- SIEM
  CS --- BS
  CS --- QZ
  PC01 -. truy cập theo policy .-> FS
  PC02 -. truy cập theo policy .-> FS
  FS -. snapshot .-> BS
  PC01 -. cách ly mô phỏng .-> QZ
  PC02 -. cách ly mô phỏng .-> QZ
```

Các đường đứt nét mô tả quan hệ logic của lab; cách ly không sửa cấu hình switch/firewall thật.
