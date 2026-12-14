# Network LAB (phần mạng - tuần 1)

Lab mạng mô phỏng hạ tầng doanh nghiệp nhỏ cho đồ án phòng chống ransomware, dựng bằng **Mininet + Open vSwitch**.
Không có mã độc thật: lab chỉ kiểm chứng phân vùng mạng, ACL và thao tác cô lập máy nghi nhiễm.

| File | Nội dung |
|---|---|
| `lab_config.yaml` | Phân hoạch VLAN 10/20/30/40/50, IP, host, switch, trunk (**nguồn sự thật duy nhất**) |
| `policies.yaml` | ACL/firewall giữa các zone, chính sách cô lập VLAN 40, kịch bản test |
| `topology.py` | Dựng topology trên Mininet, áp firewall lên r1, chạy test, lệnh `isolate`/`release` |
| `draw_topology.py` | Xuất ảnh `topology.png` / `topology.svg` từ `lab_config.yaml` |
| `netlab/` | Code dùng chung: đọc cấu hình, sinh luật iptables, bộ đánh giá luật offline, probe TCP |
| `results/` | Kết quả test lần chạy gần nhất: `connectivity.md` (bảng), `.json` (cho backend), bộ đếm iptables |
| `tests/` | Test offline (không cần root/Mininet), chạy được trên CI |

## Cài đặt (Ubuntu 22.04/24.04, máy thật hoặc VM)

```bash
sudo apt update
sudo apt install -y mininet openvswitch-switch python3-yaml python3-pytest graphviz ethtool iputils-ping
sudo systemctl enable --now openvswitch-switch
```

VM nên có ≥ 2 vCPU, 2 GB RAM. Lab chỉ chạy được trên Linux (Mininet dùng network namespace).
Trên Windows/macOS: dùng VM Ubuntu (VirtualBox/VMware) hoặc VM Mininet chính thức.

## Chạy

```bash
# 1. Kiểm tra cấu hình + chính sách offline (nhanh, không cần root)
cd network && python3 -m pytest -q && cd ..

# 2. Dựng lab, chạy toàn bộ 29 test qua 3 giai đoạn, ghi network/results/
sudo python3 network/topology.py --test

# 3. Mở CLI để demo tay
sudo python3 network/topology.py
mininet> pc01 ping -c2 fs01          # được (U04)
mininet> pc01 ping -c2 bk01          # bị chặn (B04)
mininet> isolate pc01                # pc01 -> VLAN 40, IP 192.168.40.100
mininet> fwtest isolated             # chạy bộ test giai đoạn cô lập
mininet> release pc01
mininet> fwrules                     # luật + bộ đếm gói trên firewall r1
mininet> r1 dmesg | grep QTM-DROP    # log gói bị chặn (nếu kernel hỗ trợ LOG)

# 4. Vẽ lại ảnh topology sau khi sửa lab_config.yaml
python3 network/draw_topology.py
```

Nếu báo lỗi kiểu *"openvswitch kernel module not loaded"* (container, WSL), thêm `--datapath user`
để Open vSwitch chạy datapath ở userspace. Nếu lab bị kẹt sau khi thoát bất thường: `sudo mn -c`.

## Thiết kế

- **5 VLAN** `192.168.<VLAN>.0/24`, gateway `.1` trên r1: 10 USERS, 20 SERVERS, 30 BACKUP, 40 QUARANTINE, 50 MGMT/SOC.
- **s1** (access, khu máy trạm) nối **s2** (core) bằng trunk 802.1Q mang VLAN 10 và 40.
- **r1** là router/firewall (đóng vai pfSense), mỗi VLAN một cổng vào s2; iptables sinh tự động từ `policies.yaml`.
- **Default deny** giữa các VLAN, stateful; luật quarantine đặt đầu tiên.
- **Backup chỉ PULL**: không máy trạm/máy chủ nào mở được kết nối tới VLAN 30; bk01 tự kéo dữ liệu từ fs01.
- **Cô lập** (`isolate`): đổi tag cổng access sang VLAN 40, cấp IP trong dải quarantine, xoá conntrack.
  Máy bị cô lập chỉ còn gửi telemetry tới `soc01:8000` và nhận SSH điều tra từ `adm01`.

Chi tiết và bảng luật: [`docs/Architecture.md`](../docs/Architecture.md#kiến-trúc-mạng).
