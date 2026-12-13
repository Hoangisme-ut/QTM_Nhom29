# RansomShield Lab

[![CI](https://github.com/Hoangisme-ut/QTM_Nhom29/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Hoangisme-ut/QTM_Nhom29/actions/workflows/ci.yml)

Backend tuần 1 gồm FastAPI, PostgreSQL 16 và Alembic. API cung cấp dữ liệu mẫu cho 15 thao tác REST và một luồng WebSocket. Các hành động mô phỏng trả xác nhận để thử hợp đồng API.

## Chạy bằng Docker Compose

Tại thư mục gốc, chạy các lệnh sau trong PowerShell. Biến `POSTGRES_PASSWORD` được đọc từ `.env`. Cổng HTTP mặc định là 8000 và có thể đổi qua `API_PORT`.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
curl.exe -f http://127.0.0.1:8000/health
docker compose exec api python -m pytest -q
```

API chạy migration khi khởi động. Mở [Swagger UI](http://127.0.0.1:8000/docs) để thử REST và dùng `ws://127.0.0.1:8000/ws/events` để nhận ba sự kiện mẫu.

## Tài liệu

- [CI/CD, kiểm tra local và publish image](docs/CICD.md)

- [Thiết kế gốc](docs/RansomShield_Lab.md)
- [Kế hoạch đã duyệt và giả định](docs/PLAN.md)
- [Từ điển dữ liệu và ERD](docs/Database.md)
- [Hợp đồng API và ví dụ JSON](docs/API.md)
- [Báo cáo triển khai và kết quả kiểm thử tuần 1](docs/Week1.md)
