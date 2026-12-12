# Kiến trúc và hợp đồng sự kiện

## Event Format v1

Simulator và Event Collector dùng chung schema JSON bên dưới. Tất cả bản ghi đều là dữ liệu mô phỏng; Collector phải từ chối event thiếu `is_simulated: true` hoặc thiết bị không thuộc danh sách lab. `severity_score` nằm trong khoảng 0–100; giá trị do simulator phát nên được xem là dữ liệu đầu vào, Detection Engine tự đánh giá lại theo luật.

```json
{
  "event_id": "evt_01JEVT8H5R7ZQK3P2Y6M4N9ABC",
  "simulation_id": "sim_01JSIM2C6T8VQ4K9N5M3P7WXYZ",
  "device_id": "dev-pc-01",
  "source_ip": "192.168.10.10",
  "event_type": "file_mass_modified",
  "timestamp": "2026-12-12T09:30:00.000Z",
  "file_id": "vfile-0042",
  "zone": "user",
  "is_simulated": true,
  "severity_score": 72
}
```

| Trường | Kiểu | Bắt buộc | Ý nghĩa / quy tắc |
|---|---|---:|---|
| `event_id` | string | Có | ID duy nhất toàn hệ thống cho event; không tái sử dụng khi retry. |
| `simulation_id` | string | Có | ID phiên mô phỏng tạo event, dùng gom timeline và truy vết. |
| `device_id` | string | Có | ID thiết bị đã đăng ký trong inventory lab. |
| `source_ip` | string (IPv4/IPv6) | Có | IP lab gắn với thiết bị tại thời điểm phát sinh; không dùng để gửi lưu lượng. |
| `event_type` | string enum | Có | Loại sự kiện chuẩn, ví dụ `heartbeat`, `file_copied`, `file_modified`, `canary_touched`, `backup_access_denied`, `device_quarantined`, `file_restored`. Thành viên A bổ sung enum bằng review/schema version. |
| `timestamp` | RFC 3339 UTC | Có | Thời điểm sự kiện, ISO 8601 có múi giờ, chuẩn hóa UTC (`Z`). |
| `file_id` | string \| null | Có | ID file ảo liên quan; `null` với event không tác động file. Không phải đường dẫn file hệ thống. |
| `zone` | enum | Có | Vùng lab: `user`, `server`, `backup`, `quarantine`, `admin`. |
| `is_simulated` | boolean | Có | Bắt buộc luôn là `true`; cờ an toàn, Collector từ chối `false`. |
| `severity_score` | integer 0–100 | Có | Mức nghiêm trọng thô từ simulator hoặc 0 nếu chưa chấm; Detection Engine có thể tính lại. |

### Quy tắc trao đổi

- Mã hóa payload UTF-8 JSON; API trả lỗi validation có `event_id` nếu có thể.
- Gửi lại cùng event giữ nguyên `event_id` để xử lý idempotent; cùng ID với payload khác phải bị từ chối và audit.
- Giao nhận nội bộ qua API/WebSocket có xác thực. WebSocket chỉ phát trạng thái/event tới người dùng được phân quyền.
- Khi cần trường mở rộng, thêm `schema_version`/`metadata` trong phiên bản tiếp theo thay vì đổi nghĩa các trường hiện có.
- Không đưa nội dung file, secret, thông tin người dùng thật hoặc đường dẫn filesystem thật vào payload.
