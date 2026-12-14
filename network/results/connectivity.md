# Kết quả kiểm chứng kết nối giữa các zone

- Thời điểm chạy: 2026-12-12 11:36:34 +0000
- Lệnh: `sudo python3 network/topology.py --test --datapath user`
- Tổng: **29/29 PASS**
- `allow` = ping có trả lời / TCP kết nối được; `deny` = không trả lời / timeout (bị firewall chặn).
- Cột *Luật* là luật trong `policies.yaml` quyết định kết quả (`L2` = cùng VLAN, không qua firewall).

## Giai đoạn 1 - Bình thường

| ID | Kiểm tra | Nguồn | Đích | Giao thức | Mong đợi | Thực tế | Luật | Kết quả |
|---|---|---|---|---|---|---|---|---|
| T01 | PC-01 ping File Server | pc01 (10.10.10.51) | fs01 (10.10.20.10) | ICMP | allow | allow (reply) | U04 | ✅ PASS |
| T02 | PC-01 → File Server SMB | pc01 (10.10.10.51) | fs01 (10.10.20.10) | TCP/445 | allow | allow (connected) | U01 | ✅ PASS |
| T03 | PC-01 → File Server SSH | pc01 (10.10.10.51) | fs01 (10.10.20.10) | TCP/22 | deny | deny (timeout) | default | ✅ PASS |
| T04 | PC-01 → DNS | pc01 (10.10.10.51) | dc01 (10.10.20.11) | TCP/53 | allow | allow (connected) | U02 | ✅ PASS |
| T05 | PC-01 ping Backup | pc01 (10.10.10.51) | bk01 (10.10.30.10) | ICMP | deny | deny (no reply) | B04 | ✅ PASS |
| T06 | PC-01 → Backup SSH | pc01 (10.10.10.51) | bk01 (10.10.30.10) | TCP/22 | deny | deny (timeout) | B04 | ✅ PASS |
| T07 | PC-01 → Backup MinIO | pc01 (10.10.10.51) | bk01 (10.10.30.10) | TCP/9000 | deny | deny (timeout) | B04 | ✅ PASS |
| T08 | File Server không đẩy được vào Backup | fs01 (10.10.20.10) | bk01 (10.10.30.10) | TCP/9000 | deny | deny (timeout) | B04 | ✅ PASS |
| T09 | Backup kéo dữ liệu từ File Server | bk01 (10.10.30.10) | fs01 (10.10.20.10) | TCP/445 | allow | allow (connected) | B01 | ✅ PASS |
| T10 | Agent PC-01 → backend SOC | pc01 (10.10.10.51) | soc01 (10.10.50.10) | TCP/8000 | allow | allow (connected) | U03 | ✅ PASS |
| T11 | Agent File Server → backend SOC | fs01 (10.10.20.10) | soc01 (10.10.50.10) | TCP/8000 | allow | allow (connected) | U03 | ✅ PASS |
| T12 | PC-01 không vào được zone quản trị | pc01 (10.10.10.51) | adm01 (10.10.50.20) | TCP/22 | deny | deny (timeout) | default | ✅ PASS |
| T13 | Server không mở kết nối ngược vào máy trạm | fs01 (10.10.20.10) | pc01 (10.10.10.51) | TCP/445 | deny | deny (timeout) | default | ✅ PASS |
| T14 | Quản trị SSH File Server | adm01 (10.10.50.20) | fs01 (10.10.20.10) | TCP/22 | allow | allow (connected) | M01 | ✅ PASS |
| T15 | Quản trị SSH Backup | adm01 (10.10.50.20) | bk01 (10.10.30.10) | TCP/22 | allow | allow (connected) | B02 | ✅ PASS |
| T16 | Cùng VLAN 10 (tầng 2) | pc02 (10.10.10.52) | pc03 (10.10.10.53) | ICMP | allow | allow (reply) | - | ✅ PASS |
| T17 | PC-01 ping gateway | pc01 (10.10.10.51) | 10.10.10.1 (10.10.10.1) | ICMP | allow | allow (reply) | R01 | ✅ PASS |
| T18 | PC-01 SSH vào firewall | pc01 (10.10.10.51) | 10.10.10.1 (10.10.10.1) | TCP/22 | deny | deny (timeout) | default | ✅ PASS |

## Giai đoạn 2 - Sau khi cô lập pc01 sang VLAN 40

| ID | Kiểm tra | Nguồn | Đích | Giao thức | Mong đợi | Thực tế | Luật | Kết quả |
|---|---|---|---|---|---|---|---|---|
| I01 | Máy cô lập → File Server SMB (chặn lây lan) | pc01 (10.10.40.100) | fs01 (10.10.20.10) | TCP/445 | deny | deny (timeout) | Q03 | ✅ PASS |
| I02 | Máy cô lập ping File Server | pc01 (10.10.40.100) | fs01 (10.10.20.10) | ICMP | deny | deny (no reply) | Q03 | ✅ PASS |
| I03 | Máy cô lập → Backup | pc01 (10.10.40.100) | bk01 (10.10.30.10) | TCP/22 | deny | deny (timeout) | Q03 | ✅ PASS |
| I04 | Máy cô lập → máy trạm khác | pc01 (10.10.40.100) | pc02 (10.10.10.52) | ICMP | deny | deny (no reply) | Q03 | ✅ PASS |
| I05 | Máy trạm khác → máy cô lập | pc02 (10.10.10.52) | pc01 (10.10.40.100) | TCP/445 | deny | deny (timeout) | Q04 | ✅ PASS |
| I06 | Máy cô lập vẫn gửi telemetry về SOC | pc01 (10.10.40.100) | soc01 (10.10.50.10) | TCP/8000 | allow | allow (connected) | Q01 | ✅ PASS |
| I07 | Quản trị SSH vào máy cô lập để điều tra | adm01 (10.10.50.20) | pc01 (10.10.40.100) | TCP/22 | allow | allow (connected) | Q02 | ✅ PASS |
| I08 | Máy cô lập ping gateway | pc01 (10.10.40.100) | 10.10.40.1 (10.10.40.1) | ICMP | deny | deny (no reply) | default | ✅ PASS |
| I09 | Máy trạm khác vẫn làm việc bình thường | pc02 (10.10.10.52) | fs01 (10.10.20.10) | TCP/445 | allow | allow (connected) | U01 | ✅ PASS |

## Giai đoạn 3 - Sau khi đưa pc01 về VLAN 10

| ID | Kiểm tra | Nguồn | Đích | Giao thức | Mong đợi | Thực tế | Luật | Kết quả |
|---|---|---|---|---|---|---|---|---|
| L01 | PC-01 trở lại VLAN 10, truy cập lại SMB | pc01 (10.10.10.51) | fs01 (10.10.20.10) | TCP/445 | allow | allow (connected) | U01 | ✅ PASS |
| L02 | Vẫn không chạm được Backup | pc01 (10.10.10.51) | bk01 (10.10.30.10) | TCP/22 | deny | deny (timeout) | B04 | ✅ PASS |
