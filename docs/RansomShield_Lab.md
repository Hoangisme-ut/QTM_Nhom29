# RansomShield Lab

## Đồ án cuối kỳ môn Quản trị mạng

**Đề tài:** Xây dựng hệ thống mô phỏng, phát hiện, ngăn chặn và phục hồi trước ransomware trong môi trường mạng doanh nghiệp không sử dụng mã độc.

**Tên tiếng Anh:** Ransomware Defense Simulation and Automated Incident Response in Enterprise Networks.

**Tên ứng dụng:** RansomShield Lab.

**Độ khó đề xuất:** 9/10.

> Đây là tài liệu định hướng thiết kế, triển khai và thực nghiệm, chưa phải báo cáo kết quả đã đo hoặc source code hoàn chỉnh. Mọi số liệu minh họa trong tài liệu đều là giả định. Hệ thống không sử dụng mã độc, không thực hiện mã hóa hàng loạt, không phá hủy dữ liệu và không lây lan qua mạng thật.

## Mục lục

1. [Tổng quan đề tài](#1-tổng-quan-đề-tài)
2. [Kiến trúc mô hình mạng](#2-kiến-trúc-mô-hình-mạng)
3. [Công nghệ sử dụng](#3-công-nghệ-sử-dụng)
4. [Các module chức năng chính](#4-các-module-chức-năng-chính)
5. [Cơ chế mô phỏng ransomware không dùng mã độc](#5-cơ-chế-mô-phỏng-ransomware-không-dùng-mã-độc)
6. [Thuật toán phát hiện ransomware](#6-thuật-toán-phát-hiện-ransomware)
7. [Mô phỏng khả năng phòng thủ](#7-mô-phỏng-khả-năng-phòng-thủ)
8. [Thiết kế giao diện ứng dụng](#8-thiết-kế-giao-diện-ứng-dụng)
9. [Thiết kế cơ sở dữ liệu](#9-thiết-kế-cơ-sở-dữ-liệu)
10. [Cấu trúc source code](#10-cấu-trúc-source-code)
11. [Đánh giá kết quả thực nghiệm](#11-đánh-giá-kết-quả-thực-nghiệm)
12. [Cấu trúc DOCS và báo cáo cuối kỳ](#12-cấu-trúc-docs-và-báo-cáo-cuối-kỳ)
13. [Kế hoạch triển khai](#13-kế-hoạch-triển-khai)
14. [Tài liệu tham khảo chính thống](#14-tài-liệu-tham-khảo-chính-thống)
15. [Prompt tổng thể để bắt đầu code](#15-prompt-tổng-thể-để-bắt-đầu-code)
16. [Phạm vi sản phẩm cuối cùng](#16-phạm-vi-sản-phẩm-cuối-cùng)

---

# 1. Tổng quan đề tài

Xây dựng một hệ thống mô phỏng phòng thủ ransomware đa lớp trong mạng doanh nghiệp, có khả năng giám sát, phát hiện bất thường, tự động cô lập máy trạm trong LAB và khôi phục dữ liệu thử nghiệm.

Thay vì chỉ viết chương trình phát hiện file bị thay đổi, hệ thống hướng đến một ứng dụng quản trị an ninh mạng hoàn chỉnh, có giao diện trực quan, nhiều kịch bản thực nghiệm và các chỉ số đánh giá hiệu quả phòng thủ.

Đề tài kết hợp quản trị hệ thống mạng, an toàn thông tin, lập trình ứng dụng, phân tích dữ liệu, tự động hóa và quản lý sự cố.

## 1.1. Concept UI — Security Operations Center

| Chỉ số | Giá trị minh họa |
|---|---|
| Thiết bị giám sát | 06 (5 hoạt động, 1 cô lập) |
| Mức độ đe dọa | HIGH |
| Thời gian phát hiện | 1,2 giây |
| Dữ liệu được bảo toàn | 98,4% |

Giám sát sự kiện theo thời gian thực: dashboard hiển thị chuỗi sự kiện bình thường, sự kiện bất thường tăng đột biến và thời điểm cô lập thiết bị.

| Thời điểm minh họa | Nhật ký phản ứng sự cố |
|---|---|
| 00:00 | Khởi chạy kịch bản mô phỏng |
| 00:01 | Phát hiện hành vi bất thường |
| 00:02 | Cô lập máy trạm PC-01 |
| 00:05 | Bảo vệ máy chủ dữ liệu |
| 00:08 | Khôi phục dữ liệu thử nghiệm |

> Giao diện và số liệu trên chỉ minh họa định hướng sản phẩm, không phải kết quả thực nghiệm.

# 2. Kiến trúc mô hình mạng

Xây dựng mô hình doanh nghiệp có nhiều vùng mạng riêng biệt, thay vì chỉ chạy chương trình trên một máy tính.

```mermaid
flowchart TB
    ADMIN[Admin PC / SOC Dashboard] --> FW[Firewall / Gateway<br/>ACL · Network isolation]
    FW --> SW[Core Switch]
    SW --> U
    SW --> S
    SW --> B
    SW --> Q
    subgraph U["VLAN 10 — User Network · 192.168.10.0/24"]
        PC1[PC-01 · Simulator]
        PC2[PC-02 · Agent]
    end
    subgraph S["VLAN 20 — Server Network · 192.168.20.0/24"]
        FS[File Server]
        SIEM[Security Server / SIEM / API]
    end
    subgraph B["VLAN 30 — Backup Network · 192.168.30.0/24"]
        BS[Backup Server]
        REC[Recovery Service]
    end
    subgraph Q["VLAN 40 — Quarantine · 192.168.40.0/24"]
        ISO[Vùng cách ly thiết bị]
    end
```

## 2.1. Phân hoạch địa chỉ IP

| Thiết bị | Địa chỉ IP | Chức năng |
|---|---|---|
| PC-01 | 192.168.10.10 | Máy trạm giả lập sự cố |
| PC-02 | 192.168.10.11 | Máy trạm bình thường |
| File Server | 192.168.20.10 | Máy chủ dữ liệu |
| Security Server | 192.168.20.20 | Phân tích và cảnh báo |
| Backup Server | 192.168.30.10 | Sao lưu dữ liệu |
| Admin PC | 192.168.50.10 | Quản trị hệ thống (VLAN 50) |
| Quarantine | 192.168.40.0/24 | Vùng cách ly |
| Firewall | IP theo từng VLAN | Kiểm soát truy cập |

Mô hình thể hiện kiến thức VLAN, subnet, firewall, ACL, TCP/IP, quản lý máy chủ, phân quyền truy cập và giám sát tập trung.

# 3. Công nghệ sử dụng

Python là ngôn ngữ chính; ứng dụng triển khai dưới dạng Web Application.

| Công nghệ | Mục đích |
|---|---|
| Python | Xử lý nghiệp vụ, mô phỏng sự cố |
| FastAPI | Xây dựng REST API |
| ReactJS + TypeScript | Xây dựng giao diện quản trị |
| Tailwind CSS | Thiết kế giao diện |
| PostgreSQL | Lưu trữ sự kiện và lịch sử |
| WebSocket | Cập nhật dữ liệu thời gian thực |
| Watchdog | Theo dõi thay đổi file thử nghiệm |
| Psutil | Giám sát tài nguyên hệ thống |
| SHA-256 | Kiểm tra tính toàn vẹn dữ liệu |
| Scikit-learn | Phát hiện bất thường |
| Docker Compose | Triển khai hệ thống |
| Mininet hoặc GNS3 | Mô phỏng mạng |
| Wireshark | Phân tích lưu lượng mạng |
| Wazuh (mở rộng) | Giám sát an ninh tập trung |
| OPNsense (mở rộng) | Firewall và kiểm soát truy cập |

Wazuh File Integrity Monitoring và Active Response là các chức năng tham khảo phù hợp cho cơ chế phát hiện và phản ứng tự động.

# 4. Các module chức năng chính

| STT | Module | Chức năng |
|---|---|---|
| 01 | Network Management | Quản lý thiết bị, địa chỉ IP, topology, VLAN, kết nối và trạng thái mạng. |
| 02 | Ransomware Simulator | Sinh sự kiện giả lập hành vi ransomware mà không mã hóa hoặc phá hủy dữ liệu. |
| 03 | File Integrity Monitoring | Giám sát thư mục thử nghiệm, kiểm tra SHA-256 và phát hiện thay đổi bất thường. |
| 04 | Detection Engine | Phát hiện bất thường bằng Rule-based Detection và Machine Learning. |
| 05 | Automated Incident Response | Cảnh báo, cô lập thiết bị LAB, kiểm soát kết nối và quản lý sự cố. |
| 06 | Canary File System | Sử dụng tệp mồi thử nghiệm để phát hiện sớm hành vi bất thường. |
| 07 | Backup & Recovery | Quản lý phiên bản sao lưu, phục hồi và xác minh tính toàn vẹn dữ liệu. |
| 08 | Analytics & Reporting | So sánh hiệu quả phòng thủ, thống kê sự cố và xuất báo cáo. |
| 09 | User & Access Management | Đăng nhập, phân quyền RBAC, quản lý tài khoản và audit log. |
| 10 | SOC Dashboard | Hiển thị trạng thái hệ thống, cảnh báo và sơ đồ mạng theo thời gian thực. |

# 5. Cơ chế mô phỏng ransomware không dùng mã độc

Đây là phần quan trọng nhất của đề tài. Không cần viết ransomware thật, mã hóa hàng loạt file hay tải mẫu mã độc trên Internet.

Xây dựng **Behavior Simulation Engine** chuyên sinh sự kiện tổng hợp và quản lý trạng thái dữ liệu ảo trong cơ sở dữ liệu.

| Hành vi ransomware | Phương pháp mô phỏng an toàn |
|---|---|
| Mã hóa hàng loạt file | Sinh sự kiện thay đổi trạng thái file ảo |
| Thay đổi phần mở rộng | Sinh log đổi tên file giả lập |
| Thay đổi nội dung file | Mô phỏng checksum hoặc chỉnh sửa tệp mẫu cố định trong LAB |
| Tạo thông báo đòi tiền chuộc | Hiển thị thông báo giả lập trên dashboard |
| Lây lan trong mạng | Mô phỏng sự lan truyền trạng thái trên topology |
| Tác động vào máy chủ | Sinh sự kiện truy cập tài nguyên bất thường |
| Tấn công bản sao lưu | Mô phỏng yêu cầu truy cập bị từ chối |
| Làm mất khả năng truy cập dữ liệu | Chuyển trạng thái file ảo thành `UNAVAILABLE` |

Tham khảo [MITRE ATT&CK T1486 — Data Encrypted for Impact](https://attack.mitre.org/techniques/T1486/) về hành vi và dấu hiệu phục vụ phát hiện ransomware.

## 5.1. Quy trình hoạt động toàn hệ thống

```mermaid
flowchart TD
    A[Khởi tạo môi trường LAB<br/>Thiết bị, dữ liệu, bản sao lưu] --> B[Ransomware Behavior Simulator<br/>Sinh sự kiện giả lập]
    B --> C[Event Collection<br/>Thu thập log tập trung]
    C --> D[Detection Engine<br/>Rule-based + Machine Learning]
    D --> E{Có bất thường?}
    E -->|Không| C
    E -->|Có| F[Incident Response<br/>Cảnh báo · Cô lập thiết bị LAB]
    F --> G[Recovery & Verification<br/>Phục hồi · Kiểm tra SHA-256]
    G --> H[Xuất báo cáo thực nghiệm]
```

## 5.2. Các kịch bản mô phỏng

| ID | Kịch bản | Mục đích |
|---|---|---|
| SC01 | Hoạt động mạng bình thường | Xây dựng baseline |
| SC02 | Sao chép nhiều file hợp lệ | Đánh giá cảnh báo nhầm |
| SC03 | Thay đổi file ảo hàng loạt | Kiểm tra phát hiện bất thường |
| SC04 | Sự kiện tác động vào file mồi | Kiểm tra phát hiện sớm |
| SC05 | Sự cố trên máy chủ file | Đánh giá bảo vệ tài nguyên dùng chung |
| SC06 | Lan truyền trạng thái giữa nhiều máy | Kiểm tra phân đoạn mạng |
| SC07 | Truy cập trái phép vùng backup giả lập | Kiểm tra chính sách bảo vệ backup |
| SC08 | Sự cố tổng hợp | Đánh giá toàn bộ hệ thống |

# 6. Thuật toán phát hiện ransomware

Sử dụng mô hình **Hybrid Detection**, kết hợp Rule-based Detection và Machine Learning.

## 6.1. Rule-based Detection

Hệ thống đánh giá mức độ nguy hiểm thông qua nhiều dấu hiệu thay vì chỉ dựa vào một sự kiện.

| Dấu hiệu | Điểm đề xuất |
|---|---:|
| Tần suất thay đổi file bất thường | 25 |
| Nhiều sự kiện đổi phần mở rộng | 20 |
| Tác động vào file mồi | 40 |
| Truy cập vùng backup trái phép | 25 |
| Hoạt động mạng bất thường | 15 |

Điểm rủi ro được giới hạn ở 100:

```text
Risk Score = min(100, tổng điểm của các dấu hiệu được kích hoạt)
```

| Điểm | Mức độ | Hành động đề xuất |
|---|---|---|
| 0–29 | LOW | Tiếp tục giám sát bình thường |
| 30–59 | MEDIUM | Tăng cường giám sát thiết bị |
| 60–79 | HIGH | Cảnh báo nguy hiểm, hạn chế kết nối thử nghiệm |
| 80–100 | CRITICAL | Cô lập thiết bị LAB, tạo incident, yêu cầu kiểm tra phục hồi |

Ví dụ: thay đổi file bất thường + đổi phần mở rộng + tác động file mồi = 25 + 20 + 40 = 85/100 (CRITICAL).

Các trọng số trên là tham số thiết kế ban đầu, cần điều chỉnh dựa trên thực nghiệm.

## 6.2. Machine Learning Detection

Sử dụng thuật toán **Isolation Forest** để phát hiện hành vi khác biệt so với hoạt động bình thường.

| Feature | Ý nghĩa |
|---|---|
| `file_events_per_second` | Số sự kiện file mỗi giây |
| `rename_count` | Số sự kiện đổi tên |
| `write_count` | Số sự kiện ghi file |
| `unique_files` | Số lượng file khác nhau chịu tác động |
| `canary_events` | Số sự kiện liên quan đến file mồi |
| `network_connections` | Số kết nối mạng |
| `denied_requests` | Số yêu cầu bị từ chối |
| `cpu_percent` | Mức sử dụng CPU |
| `disk_write_rate` | Tốc độ ghi ổ đĩa |

Kết hợp điểm từ hai phương pháp:

$$
Risk = 0.7 S_{rule} + 0.3 S_{ML}
$$

- $S_{rule}$: điểm đánh giá theo tập luật.
- $S_{ML}$: điểm bất thường từ Machine Learning, chuẩn hóa về thang 0–100.

Tỷ trọng 70/30 là đề xuất khởi đầu, không phải tỷ trọng tối ưu đã được chứng minh.

# 7. Mô phỏng khả năng phòng thủ

Xây dựng 4 chế độ để so sánh trong quá trình thực nghiệm.

| Level | Chế độ | Chức năng |
|---|---|---|
| 0 | No Protection | Không có cơ chế phòng thủ |
| 1 | Detection Only | Phát hiện và cảnh báo, chưa ngăn chặn |
| 2 | Detection & Prevention | Phát hiện, firewall, phân đoạn mạng và cô lập |
| 3 | Full Protection | Phát hiện, cô lập, bảo vệ dữ liệu, backup và recovery |

## 7.1. Demo mô hình lan truyền và cô lập

Mô hình dưới đây chỉ thay đổi trạng thái ảo của các thiết bị, không tác động đến thiết bị hay dữ liệu thật.

```mermaid
flowchart LR
    subgraph A[Không phòng thủ]
        A1[PC-01: Affected] --> AF[Firewall disabled]
        AF --> A2[PC-02: Affected]
        AF --> A3[PC-03: Affected]
        AF --> A4[File Server: Affected]
        AF --> A5[Backup: Affected]
    end
    subgraph B[Phòng thủ đa lớp]
        B1[PC-01: Isolated] -.-> BF[Firewall enabled]
        BF --> B2[PC-02: Protected]
        BF --> B3[PC-03: Protected]
        BF --> B4[File Server: Protected]
        BF --> B5[Backup: Protected]
    end
```

| Giai đoạn | Không phòng thủ | Phòng thủ đa lớp |
|---|---|---|
| 0 | Tất cả hoạt động bình thường | Tất cả hoạt động bình thường |
| 1 | PC-01 bị ảnh hưởng | PC-01 bị ảnh hưởng |
| 2 | PC-02 bị ảnh hưởng thêm | PC-01 được cô lập |
| 3 | PC-03 bị ảnh hưởng thêm | Các thiết bị khác được bảo toàn |
| 4 | File Server bị ảnh hưởng thêm | Các thiết bị khác được bảo toàn |
| 5 | Backup bị ảnh hưởng thêm | Các thiết bị khác được bảo toàn |

Để tăng giá trị của đồ án quản trị mạng, ngoài mô phỏng trạng thái ảo trên dashboard, kiểm chứng firewall bằng kết nối TCP hợp lệ giữa các máy ảo trong LAB. Sau khi cô lập PC-01, kiểm tra máy này không còn truy cập được File Server nhưng vẫn có thể gửi log đến hệ thống quản trị nếu chính sách cho phép.

# 8. Thiết kế giao diện ứng dụng

Giao diện SOC chuyên nghiệp, dark mode, có sidebar và cập nhật thời gian thực.

| STT | Trang giao diện | Nội dung |
|---|---|---|
| 01 | Overview Dashboard | Tổng quan hệ thống, CPU, RAM, sự kiện, cảnh báo và Risk Score |
| 02 | Network Topology | Sơ đồ mạng động, trạng thái kết nối và thiết bị bị cô lập |
| 03 | Simulation Center | Chọn kịch bản, số lượng thiết bị, tốc độ sinh sự kiện và chế độ phòng thủ |
| 04 | Incident Management | Quản lý cảnh báo, mức độ nguy hiểm, thiết bị và lịch sử xử lý |
| 05 | Backup & Recovery | Quản lý bản sao lưu, phiên bản, trạng thái phục hồi và checksum |
| 06 | Experiment Analytics | So sánh kết quả giữa các chế độ phòng thủ và xuất báo cáo |
| 07 | Device Management | Quản lý thiết bị mạng |
| 08 | Security Policies | Quản lý chính sách phòng thủ |
| 09 | Event Logs | Nhật ký sự kiện tập trung |
| 10 | User Management | Quản lý người dùng và phân quyền |
| 11 | Settings | Cấu hình ứng dụng và LAB |

# 9. Thiết kế cơ sở dữ liệu

Đề xuất 15 bảng dữ liệu.

| Bảng | Chức năng |
|---|---|
| `users` | Tài khoản |
| `roles` | Phân quyền |
| `devices` | Thiết bị mạng |
| `network_zones` | Phân vùng mạng |
| `network_links` | Liên kết giữa thiết bị |
| `file_assets` | Dữ liệu file thử nghiệm |
| `events` | Sự kiện hệ thống |
| `alerts` | Cảnh báo |
| `incidents` | Sự cố an ninh |
| `security_policies` | Chính sách phòng thủ |
| `scenarios` | Kịch bản mô phỏng |
| `simulation_runs` | Phiên thực nghiệm |
| `response_actions` | Hành động phản ứng |
| `backups` | Bản sao lưu |
| `audit_logs` | Lịch sử quản trị |

## 9.1. Sơ đồ ERD các bảng nghiệp vụ chính

```mermaid
erDiagram
    USERS }o--|| ROLES : belongs_to
    NETWORK_ZONES ||--o{ DEVICES : contains
    DEVICES ||--o{ FILE_ASSETS : stores
    DEVICES ||--o{ EVENTS : generates
    DEVICES ||--o{ NETWORK_LINKS : source_of
    DEVICES ||--o{ NETWORK_LINKS : destination_of
    EVENTS ||--o{ ALERTS : triggers
    INCIDENTS ||--o{ ALERTS : groups
    INCIDENTS ||--o{ RESPONSE_ACTIONS : requires
    FILE_ASSETS ||--o{ BACKUPS : has
    SCENARIOS ||--o{ SIMULATION_RUNS : executes
    SIMULATION_RUNS ||--o{ EVENTS : records
    SIMULATION_RUNS ||--o{ INCIDENTS : produces
    SECURITY_POLICIES ||--o{ RESPONSE_ACTIONS : controls
    USERS ||--o{ AUDIT_LOGS : creates
```

# 10. Cấu trúc source code

Kiến trúc Modular Monolith, chia module rõ ràng nhưng không cần triển khai microservices quá phức tạp cho đồ án cuối kỳ.

```text
RansomShield-Lab/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── simulation/
│   │   ├── detection/
│   │   ├── response/
│   │   ├── recovery/
│   │   ├── websocket/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── layouts/
│   └── package.json
├── agent/
│   ├── monitor.py
│   ├── collector.py
│   ├── client.py
│   └── config.yaml
├── network/
│   ├── topology.py
│   ├── policies.yaml
│   └── lab_config.yaml
├── datasets/
│   ├── normal_events.csv
│   └── simulation_events.csv
├── docs/
│   ├── SRS.md
│   ├── Architecture.md
│   ├── Database.md
│   ├── API.md
│   ├── TestPlan.md
│   └── Report.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## 10.1. Định dạng sự kiện mẫu

Cấu trúc dữ liệu để bắt đầu viết module Simulator và Detection Engine.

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

Nhãn xác định kịch bản bình thường hay bất thường nên lưu riêng để phục vụ đánh giá, không đưa trực tiếp vào đầu vào của thuật toán phát hiện.

## 10.2. Thiết kế REST API

| Method | Endpoint | Chức năng |
|---|---|---|
| POST | `/api/auth/login` | Đăng nhập |
| GET | `/api/devices` | Danh sách thiết bị |
| GET | `/api/network/topology` | Sơ đồ mạng |
| GET | `/api/scenarios` | Danh sách kịch bản |
| POST | `/api/simulation/start` | Bắt đầu mô phỏng |
| POST | `/api/simulation/stop` | Dừng mô phỏng |
| POST | `/api/simulation/reset` | Reset môi trường |
| POST | `/api/events` | Tiếp nhận sự kiện |
| GET | `/api/alerts` | Danh sách cảnh báo |
| GET | `/api/incidents` | Danh sách sự cố |
| POST | `/api/devices/{id}/isolate` | Cô lập thiết bị LAB |
| POST | `/api/devices/{id}/release` | Gỡ cô lập |
| POST | `/api/backups` | Tạo bản sao lưu |
| POST | `/api/recovery/restore` | Phục hồi dữ liệu |
| GET | `/api/reports/metrics` | Kết quả thực nghiệm |
| WS | `/ws/events` | Sự kiện thời gian thực |

# 11. Đánh giá kết quả thực nghiệm

Phần này giúp đồ án có giá trị nghiên cứu, không chỉ đơn thuần là xây dựng ứng dụng.

## 11.1. Các chỉ số đánh giá

| Chỉ số | Ý nghĩa |
|---|---|
| Detection Rate | Tỷ lệ phát hiện sự cố |
| False Positive Rate | Tỷ lệ cảnh báo nhầm |
| MTTD | Thời gian trung bình phát hiện |
| MTTC | Thời gian trung bình cô lập |
| MTTR | Thời gian trung bình phục hồi |
| Data Protection Rate | Tỷ lệ dữ liệu được bảo toàn |
| Recovery Rate | Tỷ lệ dữ liệu phục hồi thành công |
| Network Impact | Số thiết bị bị ảnh hưởng |
| CPU Overhead | Tài nguyên CPU tăng thêm |
| RAM Overhead | Tài nguyên RAM tăng thêm |

Ví dụ công thức:

$$
Detection\ Rate = \frac{TP}{TP+FN}\times100\%
$$

$$
False\ Positive\ Rate = \frac{FP}{FP+TN}\times100\%
$$

$$
Data\ Protection\ Rate = \frac{N_{protected}}{N_{total}}\times100\%
$$

Trong đó TP là số trường hợp bất thường được phát hiện đúng, FN là số trường hợp bất thường bị bỏ sót, FP là số trường hợp bình thường bị cảnh báo nhầm, TN là số trường hợp bình thường được xác định đúng. Cần thống nhất đơn vị đánh giá (phiên thực nghiệm hoặc cửa sổ sự kiện) và cách xử lý mẫu số bằng 0.

## 11.2. Biểu đồ kết quả kỳ vọng

> **Lưu ý:** Toàn bộ số liệu trong mục này là giả định để minh họa cách trình bày báo cáo, không được sử dụng như kết quả đã đo.

| Chế độ | Tỷ lệ dữ liệu bảo toàn giả định |
|---|---:|
| Level 0 — Không phòng thủ | 12% |
| Level 1 — Chỉ phát hiện | 15% |
| Level 2 — Phát hiện và ngăn chặn | 89% |
| Level 3 — Phòng thủ toàn diện | 98% |

```mermaid
xychart-beta
    title "Tỷ lệ dữ liệu bảo toàn — minh họa"
    x-axis [Level 0, Level 1, Level 2, Level 3]
    y-axis "Tỷ lệ (%)" 0 --> 100
    bar [12, 15, 89, 98]
```

Ví dụ số file ảo bị ảnh hưởng theo thời gian trên tập 1.000 file:

| Thời gian | Không phòng thủ | Chỉ phát hiện | Có ngăn chặn | Phòng thủ toàn diện |
|---|---:|---:|---:|---:|
| 0s | 0 | 0 | 0 | 0 |
| 5s | 100 | 95 | 75 | 20 |
| 10s | 250 | 240 | 110 | 20 |
| 15s | 450 | 435 | 110 | 20 |
| 20s | 620 | 600 | 110 | 20 |
| 25s | 780 | 750 | 110 | 20 |
| 30s | 880 | 850 | 110 | 20 |

```mermaid
xychart-beta
    title "Số file ảo bị ảnh hưởng theo thời gian — minh họa"
    x-axis [0s, 5s, 10s, 15s, 20s, 25s, 30s]
    y-axis "Số file ảo" 0 --> 1000
    line [0, 100, 250, 450, 620, 780, 880]
    line [0, 95, 240, 435, 600, 750, 850]
    line [0, 75, 110, 110, 110, 110, 110]
    line [0, 20, 20, 20, 20, 20, 20]
```

Thứ tự các đường: Level 0, Level 1, Level 2, Level 3.

Khi thực nghiệm chính thức, chạy cùng một kịch bản, cùng cấu hình và cùng tập sự kiện đầu vào ở cả 4 chế độ. Nên lặp lại mỗi kịch bản ít nhất 10 lần để tính trung bình và độ lệch chuẩn; lưu seed và cấu hình từng lần chạy để có thể tái lập kết quả.

Cần phân biệt rõ kết quả từ mô phỏng trạng thái ảo và kết quả từ kiểm thử firewall, giám sát file, sao lưu thực tế trong LAB. Nếu Level 1 chỉ cảnh báo mà không có tác động phòng thủ, số file bị ảnh hưởng phải giống Level 0 trong thử nghiệm có cùng đầu vào và điều kiện; các số giả định khác nhau ở bảng trên không chứng minh lợi ích của chế độ chỉ phát hiện.

# 12. Cấu trúc DOCS và báo cáo cuối kỳ

Đề xuất báo cáo khoảng 60–80 trang nếu giảng viên không giới hạn số trang.

| Chương | Nội dung | Số trang dự kiến |
|---|---|---:|
| 1 | Tổng quan đề tài, mục tiêu và phạm vi | 5 |
| 2 | Cơ sở lý thuyết ransomware và quản trị mạng | 12 |
| 3 | Phân tích yêu cầu hệ thống | 8 |
| 4 | Thiết kế kiến trúc mạng và phần mềm | 15 |
| 5 | Xây dựng và triển khai hệ thống | 15 |
| 6 | Mô phỏng, kiểm thử và đánh giá | 15 |
| 7 | Kết luận và hướng phát triển | 3 |
| | **Tổng dự kiến** | **73** |

Các sơ đồ UML và sơ đồ kỹ thuật cần có:

- Use Case Diagram.
- Class Diagram.
- Sequence Diagram.
- Activity Diagram.
- Component Diagram.
- Deployment Diagram.
- State Machine Diagram.
- Network Topology Diagram.
- Entity Relationship Diagram.
- Data Flow Diagram.

# 13. Kế hoạch triển khai

## 13.1. Roadmap phát triển trong 4 tuần

```mermaid
gantt
    title Roadmap RansomShield Lab (ngày tương đối, không phải lịch nộp)
    dateFormat YYYY-MM-DD
    axisFormat %d/%m
    section Nền tảng
    Phân tích yêu cầu     :a1, 2026-12-12, 4d
    Database và API       :a2, 2026-12-14, 5d
    section Mô phỏng và phát hiện
    Simulator             :a3, 2026-12-16, 6d
    Detection Engine      :a4, 2026-12-20, 6d
    section Phòng thủ
    Firewall và LAB       :a5, 2026-12-22, 7d
    Backup và Recovery    :a6, 2026-12-25, 6d
    section Giao diện và hoàn thiện
    Frontend              :a7, 2026-12-15, 19d
    Kiểm thử              :a8, 2026-12-31, 7d
    Docs và Báo cáo       :a9, 2026-12-12, 28d
```

Mốc ngày trên chỉ dùng để biểu diễn roadmap 4 tuần; điều chỉnh theo hạn nộp thực tế.

## 13.2. Checklist đồ án

### Tuần 1 — Nền tảng

- [ ] Khởi tạo Git repository và cấu trúc project.
- [ ] Thiết kế database và API.
- [ ] Xây dựng môi trường mạng LAB.
- [ ] Hoàn thành SRS.

### Tuần 2 — Mô phỏng và phát hiện

- [ ] Xây dựng Simulation Engine.
- [ ] Xây dựng Rule-based Detection.
- [ ] Xây dựng File Integrity Monitoring.
- [ ] Tích hợp WebSocket.

### Tuần 3 — Phòng thủ

- [ ] Firewall và network isolation.
- [ ] Backup & Recovery.
- [ ] Machine Learning Detection.
- [ ] Hoàn thiện dashboard.

### Tuần 4 — Hoàn thiện

- [ ] Chạy 8 kịch bản kiểm thử.
- [ ] So sánh 4 chế độ phòng thủ.
- [ ] Hoàn thành báo cáo và UML.
- [ ] Chuẩn bị demo bảo vệ.

# 14. Tài liệu tham khảo chính thống

| Tài liệu | Nội dung |
|---|---|
| [NIST IR 8374 Rev. 1](https://csrc.nist.gov/pubs/ir/8374/r1/final) | Quản lý rủi ro ransomware theo CSF 2.0 |
| [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework) | Khung quản trị an ninh mạng |
| [MITRE ATT&CK T1486](https://attack.mitre.org/techniques/T1486/) | Hành vi ransomware và phương pháp phát hiện |
| [CISA StopRansomware](https://www.cisa.gov/stopransomware) | Phòng ngừa và phản ứng ransomware |
| [Wazuh Documentation](https://documentation.wazuh.com/current/) | Giám sát và phản ứng tự động |
| [Microsoft Sysmon](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) | Giám sát sự kiện hệ thống |
| [Mininet](https://mininet.org/) | Mô phỏng mạng |
| [FastAPI](https://fastapi.tiangolo.com/) | Phát triển Backend |

Có thể lấy NIST CSF 2.0 làm cơ sở lý thuyết xuyên suốt đề tài, với 6 nhóm chức năng:

| Nhóm | Áp dụng trong đề tài |
|---|---|
| Govern | Chính sách, phân quyền, quản trị rủi ro |
| Identify | Kiểm kê thiết bị, tài nguyên và vùng mạng |
| Protect | Firewall, ACL, phân đoạn và sao lưu |
| Detect | FIM, sự kiện, Risk Score, phát hiện bất thường |
| Respond | Cảnh báo, quản lý sự cố và cô lập thiết bị LAB |
| Recover | Phục hồi dữ liệu và xác minh SHA-256 |

Các liên kết tham khảo được giữ từ bản thiết kế, cần kiểm tra phiên bản và ngày truy cập khi lập danh mục tài liệu chính thức.

# 15. Prompt tổng thể để bắt đầu code

Sao chép prompt sau vào công cụ hỗ trợ lập trình AI:

```text
Xây dựng đồ án cuối kỳ môn Quản trị mạng tên RansomShield Lab – Ransomware Defense Simulation and Automated Incident Response.

Sử dụng Python FastAPI, React TypeScript, Tailwind CSS, PostgreSQL, WebSocket, Docker Compose.

Kiến trúc Modular Monolith, áp dụng SOLID, phân chia Router, Service, Repository, Model, Schema.

Xây dựng 10 module: Network Management, Behavior Simulator, File Integrity Monitoring, Hybrid Detection Engine, Automated Incident Response, Canary Files, Backup & Recovery, Analytics & Reporting, RBAC, SOC Dashboard.

Simulator chỉ tạo sự kiện tổng hợp và thay đổi trạng thái file ảo trong cơ sở dữ liệu; tuyệt đối không tạo ransomware, không mã hóa hàng loạt file, không phá hủy dữ liệu, không quét hoặc lây lan qua mạng thật. Mọi kiểm thử thực tế chỉ trong LAB cô lập với tài nguyên thử nghiệm được định danh trước.

Xây dựng 8 kịch bản mô phỏng, 4 chế độ phòng thủ, topology động, Risk Scoring, Isolation Forest, audit log, kiểm tra SHA-256, sao lưu và phục hồi.

Có API start/stop/reset simulation, cảnh báo realtime, cô lập thiết bị LAB, quản trị chính sách và xuất báo cáo.

Đánh giá Detection Rate, FPR, MTTD, MTTC, MTTR, Data Protection Rate, Recovery Rate. Phân biệt rõ kết quả giả lập và kết quả đo thực tế.

Giao diện SOC chuyên nghiệp dark mode. Tạo README, SRS, Architecture, Database, API, TestPlan, Mermaid UML, Docker Compose, dữ liệu mẫu và unit test.

Trước tiên triển khai MVP chạy hoàn chỉnh gồm database, API, simulator sinh sự kiện an toàn, rule-based detection, dashboard realtime. Sau đó mới mở rộng các module còn lại.

Không sử dụng placeholder thay cho chức năng chính, không tạo số liệu thực nghiệm giả rồi trình bày như kết quả thật.
```

# 16. Phạm vi sản phẩm cuối cùng

| Tiêu chí | Mục tiêu |
|---|---|
| Module chức năng | 10 |
| Trang giao diện | 11 |
| Kịch bản mô phỏng | 8 |
| Chế độ phòng thủ | 4 |
| Bảng cơ sở dữ liệu | 15 |
| Phương pháp phát hiện | 2 |
| Phòng thủ đa lớp | Có |
| Machine Learning | Có |
| Giám sát realtime | Có |
| Mạng doanh nghiệp ảo | Có |
| Tự động phản ứng | Có |
| Sao lưu và phục hồi | Có |
| Sử dụng mã độc | Không |

**Điểm nổi bật nhất của đề tài là sự kết hợp giữa mô phỏng phần mềm và kiểm chứng quản trị mạng thực tế trong LAB.** Nếu chỉ làm giao diện mô phỏng ransomware thì chưa thể hiện đầy đủ kiến thức môn Quản trị mạng. Nếu có topology, VLAN, firewall, giám sát tập trung, cô lập thiết bị, kiểm chứng kết nối và phục hồi dữ liệu thì đề tài sẽ có chiều sâu kỹ thuật hơn.

Đây là bản thiết kế định hướng nâng cao, chưa phải source code hoàn chỉnh hay kết quả thực nghiệm đã được xác minh. Nếu cần giảm phạm vi vì cấu hình laptop hoặc thời gian thực hiện, ưu tiên các chức năng mạng, phát hiện, cô lập và phục hồi trước Machine Learning.

---

*Ghi chú xuất Markdown: các widget tương tác, hình minh họa giao diện và đồ thị trong câu trả lời ban đầu được chuyển thành bảng, sơ đồ Mermaid hoặc mô tả tĩnh. Sử dụng trình xem Markdown hỗ trợ Mermaid và LaTeX để hiển thị đầy đủ.*
