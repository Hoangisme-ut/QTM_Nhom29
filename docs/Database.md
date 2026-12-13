# Cơ sở dữ liệu RansomShield Lab

PostgreSQL 16 quản lý 15 bảng nghiệp vụ. Revision đầu là `0001_ransomshield`. Alembic ghi lịch sử ở bảng kỹ thuật `alembic_version`.

## Cột chung

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `id` | BIGINT IDENTITY | Khóa chính nội bộ, phát sinh theo BY DEFAULT. |
| `created_at` | TIMESTAMPTZ | Thời điểm tạo bản ghi, mặc định now(). |
| `updated_at` | TIMESTAMPTZ | Mặc định now(), ORM cập nhật khi sửa. |

Cả ba cột đều bắt buộc. FK dùng BIGINT với hành vi xóa mặc định NO ACTION. API trao đổi mã nghiệp vụ qua cột `code`. Thời điểm xảy ra event độc lập với thời điểm tạo bản ghi. Nhãn đánh giá chỉ lưu trong kịch bản.

## Quan hệ

```mermaid
erDiagram
    roles ||--o{ users : role_id
    network_zones ||--o{ devices : zone_id
    devices ||--o{ network_links : source_device_id
    devices ||--o{ network_links : destination_device_id
    devices ||--o{ file_assets : device_id
    scenarios ||--o{ simulation_runs : scenario_id
    simulation_runs ||--o{ events : simulation_run_id
    devices ||--o{ events : device_id
    file_assets |o--o{ events : file_asset_id
    network_zones ||--o{ events : zone_id
    simulation_runs ||--o{ incidents : simulation_run_id
    devices ||--o{ incidents : device_id
    events ||--o{ alerts : event_id
    incidents |o--o{ alerts : incident_id
    incidents |o--o{ response_actions : incident_id
    security_policies |o--o{ response_actions : policy_id
    devices ||--o{ response_actions : device_id
    file_assets ||--o{ backups : file_asset_id
    users |o--o{ audit_logs : user_id
```

## roles

Vai trò.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã vai trò. Duy nhất. |
| `name` | TEXT | — | Tên hiển thị. |

Ràng buộc bổ sung

- `btrim(code) <> ''`

## users

Tài khoản.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `username` | TEXT | — | Tên đăng nhập. Duy nhất. |
| `password_hash` | TEXT | — | Giá trị băm mật khẩu. |
| `role_id` | BIGINT | — | Vai trò của tài khoản. FK → `roles.id`. |
| `is_active` | BOOLEAN | — | Trạng thái kích hoạt. Mặc định true. |

Chỉ mục B-tree trên `(role_id)`.

## network_zones

Phân vùng mạng.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã vùng. Duy nhất. |
| `name` | TEXT | — | Tên vùng. |
| `vlan_id` | SMALLINT | — | Số VLAN. Duy nhất. |
| `subnet` | CIDR | — | Dải địa chỉ mạng. Duy nhất. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `vlan_id BETWEEN 1 AND 4094`

## devices

Thiết bị.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã thiết bị. Duy nhất. |
| `name` | TEXT | — | Tên hiển thị. |
| `zone_id` | BIGINT | — | Vùng quản lý hiện tại. FK → `network_zones.id`. |
| `ip_address` | INET | — | Địa chỉ của thiết bị. Duy nhất. |
| `status` | TEXT | — | Trạng thái kết nối. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `status IN ('ONLINE', 'OFFLINE', 'ISOLATED')`

Chỉ mục B-tree trên `(zone_id)`.

## network_links

Liên kết có hướng.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `source_device_id` | BIGINT | — | Thiết bị nguồn. FK → `devices.id`. |
| `destination_device_id` | BIGINT | — | Thiết bị đích. FK → `devices.id`. |

Ràng buộc bổ sung

- `source_device_id <> destination_device_id`
- Duy nhất theo `source_device_id, destination_device_id`.

Chỉ mục B-tree trên `(destination_device_id)`.

## file_assets

Tài sản ảo.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã file. Duy nhất. |
| `device_id` | BIGINT | — | Thiết bị lưu trữ. FK → `devices.id`. |
| `virtual_path` | TEXT | — | Đường dẫn logic trong lab. |
| `is_canary` | BOOLEAN | — | Đánh dấu file mồi. Mặc định false. |
| `status` | TEXT | — | Trạng thái truy cập. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `status IN ('AVAILABLE', 'UNAVAILABLE')`
- Duy nhất theo `device_id, virtual_path`.

## scenarios

Kịch bản.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã kịch bản. Duy nhất. |
| `name` | TEXT | — | Tên kịch bản. |
| `purpose` | TEXT | — | Mục đích đánh giá. |
| `evaluation_label` | TEXT | — | Nhãn tham chiếu để đánh giá theo phiên. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `evaluation_label IN ('NORMAL', 'ABNORMAL')`

## simulation_runs

Phiên mô phỏng.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã phiên. Duy nhất. |
| `scenario_id` | BIGINT | — | Kịch bản của phiên. FK → `scenarios.id`. |
| `defense_level` | SMALLINT | — | Chế độ phòng thủ. |
| `status` | TEXT | — | Trạng thái phiên. |
| `started_at` | TIMESTAMPTZ | — | Thời điểm bắt đầu. |
| `ended_at` | TIMESTAMPTZ | Có | Thời điểm kết thúc. |
| `seed` | BIGINT | Có | Hạt giống để tái lập. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `defense_level BETWEEN 0 AND 3`
- `(status = 'RUNNING' AND ended_at IS NULL) OR (status IN ('STOPPED', 'COMPLETED') AND ended_at IS NOT NULL AND ended_at >= started_at)`

Chỉ mục B-tree trên `(scenario_id)`.

## events

Sự kiện.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã event_id. Duy nhất. |
| `simulation_run_id` | BIGINT | — | Phiên phát sinh. FK → `simulation_runs.id`. |
| `device_id` | BIGINT | — | Thiết bị phát sinh. FK → `devices.id`. |
| `source_ip` | INET | — | Địa chỉ nguồn khi ghi nhận. |
| `event_type` | TEXT | — | Loại sự kiện tổng hợp. |
| `timestamp` | TIMESTAMPTZ | — | Thời điểm xảy ra. |
| `file_asset_id` | BIGINT | Có | Tài sản liên quan nếu có. FK → `file_assets.id`. |
| `zone_id` | BIGINT | — | Vùng tại thời điểm xảy ra. FK → `network_zones.id`. |
| `is_simulated` | BOOLEAN | — | Dấu hiệu nguồn mô phỏng. Mặc định true. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `btrim(event_type) <> ''`

Chỉ mục B-tree trên `(device_id, timestamp)`, `(simulation_run_id, timestamp)`, `(file_asset_id)`, `(zone_id)`.

## incidents

Sự cố.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã sự cố. Duy nhất. |
| `simulation_run_id` | BIGINT | — | Phiên xảy ra sự cố. FK → `simulation_runs.id`. |
| `device_id` | BIGINT | — | Thiết bị chính. FK → `devices.id`. |
| `title` | TEXT | — | Tiêu đề. |
| `status` | TEXT | — | Trạng thái xử lý. |
| `risk_score` | SMALLINT | — | Điểm rủi ro. |
| `severity` | TEXT | — | Mức độ theo điểm. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `status IN ('OPEN', 'RESOLVED')`
- `((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND 59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = 'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))`

Chỉ mục B-tree trên `(simulation_run_id)`, `(device_id)`.

## alerts

Cảnh báo.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã cảnh báo. Duy nhất. |
| `event_id` | BIGINT | — | Sự kiện nguồn để truy ra thiết bị. FK → `events.id`. |
| `incident_id` | BIGINT | Có | Sự cố tiếp nhận cảnh báo. FK → `incidents.id`. |
| `message` | TEXT | — | Nội dung cảnh báo. |
| `risk_score` | SMALLINT | — | Điểm rủi ro. |
| `severity` | TEXT | — | Mức độ theo điểm. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND 59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = 'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))`

Chỉ mục B-tree trên `(event_id)`, `(incident_id)`.

## security_policies

Chính sách phòng thủ.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã chính sách. Duy nhất. |
| `name` | TEXT | — | Tên chính sách. |
| `defense_level` | SMALLINT | — | Chế độ áp dụng. |
| `enabled` | BOOLEAN | — | Cờ kích hoạt. Mặc định true. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `defense_level BETWEEN 0 AND 3`

## response_actions

Hành động phản ứng.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã hành động. Duy nhất. |
| `incident_id` | BIGINT | Có | Sự cố liên quan nếu có. FK → `incidents.id`. |
| `policy_id` | BIGINT | Có | Chính sách kích hoạt nếu có. FK → `security_policies.id`. |
| `device_id` | BIGINT | — | Thiết bị đích. FK → `devices.id`. |
| `action_type` | TEXT | — | Hành động mô phỏng. |
| `status` | TEXT | — | Trạng thái thực hiện. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `action_type IN ('ISOLATE', 'RELEASE', 'RESTORE')`
- `status IN ('PENDING', 'COMPLETED', 'FAILED')`

Chỉ mục B-tree trên `(incident_id)`, `(policy_id)`, `(device_id)`.

## backups

Phiên bản sao lưu.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `code` | TEXT | — | Mã bản sao. Duy nhất. |
| `file_asset_id` | BIGINT | — | Tài sản được sao lưu. FK → `file_assets.id`. |
| `version` | INTEGER | — | Số phiên bản theo từng file. |
| `sha256` | TEXT | — | Checksum của phiên bản. |
| `status` | TEXT | — | Trạng thái phiên bản. |

Ràng buộc bổ sung

- `btrim(code) <> ''`
- `version > 0`
- `sha256 ~ '^[0-9a-f]{64}$'`
- `status IN ('AVAILABLE', 'RESTORED')`
- Duy nhất theo `file_asset_id, version`.

## audit_logs

Nhật ký quản trị.

| Cột | Kiểu | NULL | Mô tả |
|---|---|---|---|
| `user_id` | BIGINT | Có | Tài khoản thực hiện nếu có. FK → `users.id`. |
| `actor_type` | TEXT | — | Loại tác nhân. |
| `action` | TEXT | — | Tên hành động. |
| `target_code` | TEXT | Có | Mã đối tượng tại thời điểm ghi. |

Ràng buộc bổ sung

- `(actor_type = 'USER' AND user_id IS NOT NULL) OR (actor_type = 'SYSTEM' AND user_id IS NULL)`
- `btrim(action) <> ''`

Chỉ mục B-tree trên `(user_id)`.
