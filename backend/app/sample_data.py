"""Synthetic API fixtures. All identifiers and responses are local sample data."""

from app import schemas as s

DEVICES = [
    s.Device(
        device_id="PC-01",
        name="PC-01",
        ip_address="192.168.10.10",
        zone="USER_NETWORK",
        status="ONLINE",
    ),
    s.Device(
        device_id="PC-02",
        name="PC-02",
        ip_address="192.168.10.11",
        zone="USER_NETWORK",
        status="ONLINE",
    ),
    s.Device(
        device_id="FILE-SRV",
        name="File Server",
        ip_address="192.168.20.10",
        zone="SERVER_NETWORK",
        status="ONLINE",
    ),
    s.Device(
        device_id="SEC-SRV",
        name="Security Server",
        ip_address="192.168.20.20",
        zone="SERVER_NETWORK",
        status="ONLINE",
    ),
    s.Device(
        device_id="BACKUP-SRV",
        name="Backup Server",
        ip_address="192.168.30.10",
        zone="BACKUP_NETWORK",
        status="ONLINE",
    ),
    s.Device(
        device_id="ADMIN-PC",
        name="Admin PC",
        ip_address="192.168.50.10",
        zone="ADMIN_NETWORK",
        status="ONLINE",
    ),
]

ZONES = [
    s.Zone(
        zone="USER_NETWORK",
        vlan_id=10,
        subnet="192.168.10.0/24",
    ),
    s.Zone(
        zone="SERVER_NETWORK",
        vlan_id=20,
        subnet="192.168.20.0/24",
    ),
    s.Zone(
        zone="BACKUP_NETWORK",
        vlan_id=30,
        subnet="192.168.30.0/24",
    ),
    s.Zone(
        zone="QUARANTINE",
        vlan_id=40,
        subnet="192.168.40.0/24",
    ),
    s.Zone(
        zone="ADMIN_NETWORK",
        vlan_id=50,
        subnet="192.168.50.0/24",
    ),
]

TOPOLOGY = s.Topology(
    zones=ZONES,
    devices=DEVICES,
    gateway="FIREWALL",
    links=[
        s.Link(source=device.device_id, destination="FIREWALL") for device in DEVICES
    ],
)

SCENARIOS = [
    s.Scenario(
        scenario_id="SC01",
        name="Hoạt động mạng bình thường",
        purpose="Xây dựng baseline",
    ),
    s.Scenario(
        scenario_id="SC02",
        name="Sao chép nhiều file hợp lệ",
        purpose="Đánh giá cảnh báo nhầm",
    ),
    s.Scenario(
        scenario_id="SC03",
        name="Thay đổi file ảo hàng loạt",
        purpose="Kiểm tra phát hiện bất thường",
    ),
    s.Scenario(
        scenario_id="SC04",
        name="Sự kiện tác động vào file mồi",
        purpose="Kiểm tra phát hiện sớm",
    ),
    s.Scenario(
        scenario_id="SC05",
        name="Sự cố trên máy chủ file",
        purpose="Đánh giá bảo vệ tài nguyên dùng chung",
    ),
    s.Scenario(
        scenario_id="SC06",
        name="Lan truyền trạng thái giữa nhiều máy",
        purpose="Kiểm tra phân đoạn mạng",
    ),
    s.Scenario(
        scenario_id="SC07",
        name="Truy cập trái phép vùng backup giả lập",
        purpose="Kiểm tra chính sách bảo vệ backup",
    ),
    s.Scenario(
        scenario_id="SC08",
        name="Sự cố tổng hợp",
        purpose="Đánh giá toàn bộ hệ thống",
    ),
]

EVENTS = [
    s.Event(
        event_id="EVT-00001",
        simulation_id="SIM-001",
        device_id="PC-01",
        source_ip="192.168.10.10",
        event_type="FILE_CHANGE_SIMULATED",
        timestamp="2026-12-12T00:00:00Z",
        file_id="FILE-001",
        zone="USER_NETWORK",
        is_simulated=True,
    ),
    s.Event(
        event_id="EVT-00002",
        simulation_id="SIM-001",
        device_id="PC-01",
        source_ip="192.168.10.10",
        event_type="FILE_RENAME_SIMULATED",
        timestamp="2026-12-12T00:00:01Z",
        file_id="FILE-001",
        zone="USER_NETWORK",
        is_simulated=True,
    ),
    s.Event(
        event_id="EVT-00003",
        simulation_id="SIM-001",
        device_id="PC-01",
        source_ip="192.168.10.10",
        event_type="CANARY_TOUCH_SIMULATED",
        timestamp="2026-12-12T00:00:02Z",
        file_id="FILE-002",
        zone="USER_NETWORK",
        is_simulated=True,
    ),
]

ALERTS = [
    s.Alert(
        alert_id="ALT-001",
        event_id="EVT-00003",
        device_id="PC-01",
        message="File mồi ghi nhận thay đổi mô phỏng",
        risk_score=85,
        severity="CRITICAL",
    ),
]

INCIDENTS = [
    s.Incident(
        incident_id="INC-001",
        simulation_id="SIM-001",
        device_id="PC-01",
        title="Thay đổi file mồi trên PC-01",
        status="OPEN",
        risk_score=85,
        severity="CRITICAL",
    ),
]

TOKEN = s.Token(
    access_token="ransomshield-sample-token",
    token_type="bearer",
)

STARTED = s.RunStarted(
    simulation_id="SIM-001",
    scenario_id="SC04",
    defense_level=3,
    status="RUNNING",
)

STOPPED = s.RunStopped(
    simulation_id="SIM-001",
    status="STOPPED",
)

RESET = s.ResetResult(
    status="RESET",
)

RECEIPT = s.EventReceipt(
    event_id="EVT-00001",
    status="ACCEPTED",
)

ISOLATED = s.DeviceState(
    device_id="PC-01",
    status="ISOLATED",
)

RELEASED = s.DeviceState(
    device_id="PC-01",
    status="ONLINE",
)

BACKUP = s.BackupResult(
    backup_id="BKP-001",
    file_id="FILE-001",
    status="AVAILABLE",
)

RESTORED = s.BackupResult(
    backup_id="BKP-001",
    file_id="FILE-001",
    status="RESTORED",
)

METRICS = s.Metrics(
    is_sample=True,
    note="không phải kết quả đo thực tế",
    detection_rate_pct=95,
    false_positive_rate_pct=3,
    mttd_seconds=1.2,
    mttc_seconds=2,
    mttr_seconds=8,
    data_protection_rate_pct=98,
    recovery_rate_pct=99,
    network_impact_devices=1,
    cpu_overhead_pct=4,
    ram_overhead_mib=32,
)
