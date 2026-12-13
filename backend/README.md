# RansomShield Lab backend

Từ thư mục gốc, tạo `.env` bằng cách sao chép `.env.example` nếu chưa có cấu hình. Khởi động bằng `docker compose up -d --build`. Service api chạy Alembic trước Uvicorn. Swagger ở [localhost:8000/docs](http://127.0.0.1:8000/docs).

```shell
docker compose exec api alembic current
docker compose exec api python -m pytest -q
```

Bài kiểm thử migration khởi tạo database tạm trong service PostgreSQL 16, chạy upgrade, downgrade rồi upgrade lại và thu hồi database đó. User PostgreSQL trong Compose có quyền tạo database.

Xem [hợp đồng API](../docs/API.md) và [từ điển dữ liệu](../docs/Database.md).
