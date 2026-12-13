# Báo cáo tuần 1 — RansomShield Lab

Nhánh `feature/db-schema-api-skeleton` chuyển template FastAPI thành stack cục bộ gồm api và db. Baseline trên main là `cac2afe` (chore: import fastapi template). Tài liệu thiết kế gốc được đưa vào baseline trước khi chỉnh template.

## Nghiệm thu

| Tiêu chí | Kết quả thực chạy |
|---|---|
| Docker Compose mặc định | Đạt. Build và khởi động từ gốc bằng `docker compose up -d --build`, sau đó kiểm tra lại bằng `docker compose up -d`. Compose liệt kê đúng api và db, PostgreSQL 16 healthy. |
| Thứ tự khởi động và kết nối DB | Đạt. Log ghi nhận migration lên 0001_ransomshield trước Uvicorn. GET /health qua cổng host trả HTTP 200 và `{"status":"ok"}`. |
| Migration và schema | Đạt. `alembic heads` và `alembic current` cùng trỏ tới 0001_ransomshield. Test tạo database tạm, chạy upgrade head, so khớp tập 15 tên bảng cùng alembic_version, chạy alembic check, downgrade base rồi upgrade head lần hai. Ở base chỉ còn alembic_version. |
| REST và Swagger | Đạt. TestClient gọi 15 thao tác. Swagger trả HTTP 200 và OpenAPI chứa đúng 15 thao tác. Kiểm tra bổ sung qua Uvicorn đối chiếu JSON của cả 15 response với các ví dụ mẫu. |
| WebSocket | Đạt. TestClient nhận ba JSON event. Client kết nối qua Uvicorn đo hai khoảng cách liên tiếp là 1,0 giây, nhận pong sau frame thứ ba, rồi chờ thêm 1,2 giây mà không nhận thêm event. |
| Dữ liệu giả và nhãn | Đạt. Metrics có đủ 10 chỉ số, cờ is_sample và ghi chú bắt buộc. Event có thêm evaluation_label bị từ chối bằng HTTP 422. |
| Bộ pytest | 23 passed, 1 warning. Starlette cảnh báo adapter TestClient dùng httpx đang được chuyển sang httpx2. |

Các bài kiểm tra chạy trên Docker cục bộ. Con số một giây ở trên là khoảng phát message của WebSocket. Các con số trong response metrics chỉ dùng để minh họa giao diện API.

## Giả định đã áp dụng

- Admin PC dùng 192.168.50.10 trong VLAN 50. Fixture dùng sáu thiết bị có IP ở mục 2.1. PC-03 chỉ xuất hiện trong hình minh họa và chưa được gán IP. Gateway FIREWALL là nút logic.
- SC01–SC02 là bình thường, SC03–SC08 là bất thường. Nhãn thuộc kịch bản và dùng để đánh giá theo phiên. Cảnh báo truy ngược ra thiết bị qua event.
- Tác nhân SYSTEM có user_id rỗng, tác nhân USER cần user_id. Hành động thủ công có thể để trống cả policy_id và incident_id.
- Mỗi thao tác điều khiển trả xác nhận từ fixture trong bộ nhớ. Login trả token mẫu và GET /health là route vận hành độc lập với 15 thao tác REST.
- Database thử nghiệm được tạo trong cùng service db khi chạy pytest. Vòng downgrade chỉ tác động đến database do chính bài test tạo.

Chi tiết hợp đồng, đơn vị của metrics và ràng buộc nằm trong [kế hoạch](PLAN.md), [từ điển database](Database.md) và [tài liệu API](API.md).

## Thư viện khai báo trực tiếp

Phiên bản bên dưới là các phiên bản thực tế trong image kiểm thử. Khoảng phiên bản được khai báo trong `backend/requirements.txt`.

| Mục đích | Thư viện |
|---|---|
| HTTP và WebSocket | FastAPI 0.168.0, Uvicorn 0.56.0, websockets 16.1.1 |
| Schema và cấu hình | Pydantic 2.14.4, pydantic-settings 2.16.4 |
| ORM, migration, driver | SQLAlchemy 2.0.59, Alembic 1.20.1, psycopg[binary] 3.3.10 |
| Kiểm thử | pytest 9.2.0, httpx 0.28.1 |

## Chạy lại từ thư mục gốc

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose ps
curl.exe -f http://127.0.0.1:8000/health
docker compose exec api alembic heads
docker compose exec api alembic current
docker compose exec api python -m pytest -q
```

Để xem riêng các bước upgrade/downgrade cùng lệnh kiểm tra sai lệch giữa ORM và migration, chạy `docker compose exec api python -m pytest -q -s tests/test_migrations.py`. Có thể dừng stack bằng `docker compose down` và dùng lại volume khi khởi động lần sau.

## Kiểm kê file so với main

### Giữ lại từ template trong backend

- `backend/.dockerignore`
- `backend/.gitignore`
- `backend/app/__init__.py`
- `backend/app/alembic/README`
- `backend/app/api/__init__.py`
- `backend/app/core/__init__.py`
- `backend/tests/__init__.py`
- `backend/tests/api/__init__.py`

Tệp `docs/RansomShield_Lab.md` là nguồn thiết kế. `.gitignore` ở gốc tiếp tục loại trừ `.env`. Các thư mục frontend và công cụ template ngoài phạm vi backend không tham gia stack tuần 1.

### Sửa

- `.github/workflows/test-backend.yml`
- `.github/workflows/test-docker-compose.yml`
- `README.md`
- `backend/Dockerfile`
- `backend/README.md`
- `backend/alembic.ini`
- `backend/app/alembic/env.py`
- `backend/app/alembic/script.py.mako`
- `backend/app/api/main.py`
- `backend/app/core/config.py`
- `backend/app/core/db.py`
- `backend/app/main.py`
- `backend/tests/conftest.py`
- `pyproject.toml`
- `scripts/test-local.sh`
- `scripts/test.sh`

### Xóa

- `backend/app/alembic/versions/.keep`
- `backend/app/alembic/versions/1a31ce608336_add_cascade_delete_relationships.py`
- `backend/app/alembic/versions/9c0a54914c78_add_max_length_for_string_varchar_.py`
- `backend/app/alembic/versions/d98dd8ec85a3_edit_replace_id_integers_in_all_models_.py`
- `backend/app/alembic/versions/e2412789c190_initialize_models.py`
- `backend/app/alembic/versions/fe56fa70289e_add_created_at_to_user_and_item.py`
- `backend/app/api/deps.py`
- `backend/app/api/routes/__init__.py`
- `backend/app/api/routes/items.py`
- `backend/app/api/routes/login.py`
- `backend/app/api/routes/private.py`
- `backend/app/api/routes/users.py`
- `backend/app/api/routes/utils.py`
- `backend/app/core/security.py`
- `backend/app/crud.py`
- `backend/app/email-templates/new_account.html`
- `backend/app/email-templates/reset_password.html`
- `backend/app/email-templates/test_email.html`
- `backend/app/initial_data.py`
- `backend/app/models.py`
- `backend/app/utils.py`
- `backend/pyproject.toml`
- `backend/scripts/format.sh`
- `backend/scripts/lint.sh`
- `backend/scripts/prestart.sh`
- `backend/scripts/test.sh`
- `backend/scripts/tests-start.sh`
- `backend/tests/api/routes/__init__.py`
- `backend/tests/api/routes/test_items.py`
- `backend/tests/api/routes/test_login.py`
- `backend/tests/api/routes/test_private.py`
- `backend/tests/api/routes/test_users.py`
- `backend/tests/crud/__init__.py`
- `backend/tests/crud/test_user.py`
- `backend/tests/scripts/__init__.py`
- `backend/tests/utils/__init__.py`
- `backend/tests/utils/item.py`
- `backend/tests/utils/user.py`
- `backend/tests/utils/utils.py`
- `compose.deploy.yml`
- `compose.override.yml`
- `compose.yml`
- `uv.lock`

### Thêm

- `.env.example`
- `backend/app/alembic/versions/0001_ransomshield.py`
- `backend/app/api/alerts.py`
- `backend/app/api/auth.py`
- `backend/app/api/backups.py`
- `backend/app/api/devices.py`
- `backend/app/api/events.py`
- `backend/app/api/incidents.py`
- `backend/app/api/network.py`
- `backend/app/api/recovery.py`
- `backend/app/api/reports.py`
- `backend/app/api/scenarios.py`
- `backend/app/api/simulation.py`
- `backend/app/models/__init__.py`
- `backend/app/sample_data.py`
- `backend/app/schemas/__init__.py`
- `backend/app/websocket/__init__.py`
- `backend/app/websocket/events.py`
- `backend/requirements.txt`
- `backend/tests/api/test_contract.py`
- `backend/tests/test_migrations.py`
- `docker-compose.yml`
- `docs/API.md`
- `docs/Database.md`
- `docs/PLAN.md`
- `docs/Week1.md`
