# CI/CD cho RansomShield Lab

**Bản nháp Giai đoạn 0, chờ duyệt.** Nhánh triển khai là `feature/db-schema-api-skeleton`, PR #5 vào `main`. Mục tiêu là kiểm tra backend và publish image đã qua CI lên GHCR. Frontend chưa nằm trong pipeline.

## Hiện trạng trên PR

Tại commit `38ed6a2`, Test Backend đã đạt. Các check lỗi gồm bốn shard Playwright, phần tổng hợp Playwright, pre-commit và Compose. Log Compose dừng ở lần gọi `/health` với `curl: (56) Recv failure: Connection reset by peer`. Service db có healthcheck, api mới chỉ có điều kiện khởi động sau db. Smoke cần chờ HTTP 200 có thời hạn, kể cả khi kết nối đầu tiên bị reset. [PR #5](https://github.com/Hoangisme-ut/QTM_Nhom29/pull/5) · [Log Compose](https://github.com/Hoangisme-ut/QTM_Nhom29/actions/runs/49125304498/job/151115587085)

## Kiểm kê toàn bộ .github tại commit 38ed6a2

Các đường dẫn dưới đây tính từ `.github/`. Có 21 file, gồm 15 workflow, một lockfile và năm file cấu hình. Cây hiện tại không có thư mục ISSUE_TEMPLATE, file labeler riêng hay workflow smokeshow.

| File | Quyết định | Lý do |
|---|---|---|
| `artifact-viewer.yml` | Xóa | Khai báo artifact coverage của Test Backend cũ. |
| `dependabot.yml` | Sửa | Theo dõi hằng tuần GitHub Actions ở gốc, pip và Docker ở /backend. Bỏ lịch uv, Bun và frontend của template. |
| `latest-changes.yml` | Xóa | Quy tắc gắn nhãn changelog dành cho template. |
| `pr-push.yml` | Xóa | Cấp luồng tự push cho workflow pre-commit sắp bỏ. |
| `pr-submit.yml` | Xóa | Hai bot gửi PR cập nhật hook và release đều được bỏ. |
| `workflows/actions.lock` | Xóa | Ánh xạ tag của workflow cũ. Workflow mới pin trực tiếp SHA đầy đủ trên từng action bên ngoài. |
| `workflows/add-to-project.yml` | Xóa | Trỏ đến GitHub Project của tổ chức fastapi và dùng PROJECTS_TOKEN. |
| `workflows/bump-pre-commit-hooks.yml` | Xóa | Bot chỉ chạy cho owner fastapi, tự tạo PR bằng pr-submit. |
| `workflows/coverage-status.yml` | Xóa | Đọc artifact của Test Backend và ghi trạng thái coverage riêng. |
| `workflows/create-draft-release.yml` | Xóa | Tạo GitHub Release từ nhãn PR và release notes của template. |
| `workflows/deploy-docker-compose.yml` | Xóa | Triển khai lên runner self-hosted bằng hai file Compose đã xóa. |
| `workflows/deploy.yml` | Xóa | Build frontend và triển khai FastAPI Cloud với secret riêng. |
| `workflows/detect-conflicts.yml` | Xóa | Bot gắn nhãn xung đột có quyền ghi PR. GitHub đã hiển thị tình trạng xung đột. |
| `workflows/guard-dependencies.yml` | Xóa | Áp dụng chính sách tổ chức của template trên master và uv.lock, có thể tự đóng PR. |
| `workflows/issue-manager.yml` | Xóa | Quản lý issue và nhãn riêng của owner fastapi. |
| `workflows/playwright.yml` | Xóa | Bốn shard kiểm thử frontend gọi hợp đồng login/users/items cũ. Frontend chưa nằm trong pipeline. |
| `workflows/pre-commit.yml` | Xóa | Cài Bun, tạo client và tự push. Ruff chạy trong CI, cấu hình hook nhẹ tiếp tục dùng tại máy phát triển. |
| `workflows/prepare-release.yml` | Xóa | Bot chuẩn bị release notes và PR của template. Tag phiên bản sẽ kích hoạt publish image. |
| `workflows/test-backend.yml` | Gộp rồi xóa | Chuyển pytest trong container sang job test và việc xác minh schema sang migration. |
| `workflows/test-docker-compose.yml` | Gộp rồi xóa | Chuyển kiểm tra HTTP sang smoke và thêm OpenAPI, WebSocket cùng bước chờ sẵn sàng. |
| `workflows/zizmor.yml` | Xóa | Workflow độc lập của template tạo thêm check trên PR và xin quyền security-events. CI mới kiểm tra workflow bằng actionlint và pin action. |

## Workflow đề xuất

| File mới | Trigger | Jobs và điều kiện |
|---|---|---|
| `.github/workflows/ci.yml` | PR vào main, push lên main, workflow_call | lint, test, migration, smoke. Audit là advisory. Hủy run cũ theo caller và ref, tách nhóm CI trực tiếp và CI do CD gọi. |
| `.github/workflows/cd.yml` | Push lên main hoặc tag khớp `v*.*.*` | verify gọi CI tại cùng commit, publish có `needs: verify`. Chỉ publish sau khi các check bắt buộc thành công. |

Chọn `workflow_call` để cả tag mới cũng kiểm tra được chính commit sắp đóng gói. CD gọi workflow trong repo bằng đường dẫn tương đối và build cùng SHA. Với hai trigger push main đã yêu cầu, main chạy một lượt CI độc lập và một lượt do CD gọi. PR chỉ chạy CI. [Tài liệu GitHub về reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)

```mermaid
flowchart TD
    PR[PR vào main] --> CI[CI]
    MAIN[Push main] --> CI
    MAIN --> CD[CD]
    TAG[Push tag phiên bản] --> CD
    CD --> VERIFY[Gọi CI trên SHA của push]
    CI --> JOBS[lint / test / migration / smoke]
    VERIFY --> GATE{Bốn kiểm tra đạt?}
    GATE -->|Có| IMAGE[Build và publish GHCR]
    GATE -->|Không| STOP[Dừng publish]
```

| Job | Cách chạy và tiêu chí |
|---|---|
| lint | Python 3.13, Ruff dùng chung phiên bản ở local, CI và hook. Chạy `ruff check backend`, `ruff format --check backend`, kiểm tra YAML và actionlint cho hai workflow. |
| test | Copy .env.example vào .env trên runner mới, Compose up với build, chờ api sẵn sàng rồi chạy `docker compose exec -T api python -m pytest -q`. Giữ đủ 23 test hiện tại. |
| migration | Dùng riêng job có tên migration để đọc log trực tiếp. Chạy `pytest -q -s tests/test_migrations.py` trong api. Test hiện tại tạo DB PostgreSQL rỗng, upgrade head, so khớp đủ 15 tên bảng, alembic check, downgrade base rồi upgrade lại. |
| smoke | Trên stack đã build, kiểm tra HTTP 200 chính xác tại /health, đọc /openapi.json và đếm đúng 15 phương thức REST. Mở ws://127.0.0.1:8000/ws/events với timeout, xác minh JSON của ít nhất một event qua Uvicorn. |
| audit | Chạy pip-audit trên backend/requirements.txt và ghi kết quả vào job summary. Đề xuất dùng ma trận lint/audit trong ci.yml. Trên push hoặc khi CD gọi CI, audit là job riêng với continue-on-error. Trên PR, ma trận chỉ tạo lint, kèm bước audit advisory bên trong lint. Như vậy PR chỉ hiển thị bốn tên check yêu cầu. |
| publish | Build context backend, dùng backend/Dockerfile, Buildx và cache type=gha. Login bằng github.actor và GITHUB_TOKEN. Metadata tạo tag sha ngắn, latest chỉ trên main, SemVer cho tag phiên bản. Tắt latest tự sinh từ SemVer. Image là `ghcr.io/hoangisme-ut/qtm_nhom29/backend`. |

Các job Compose in log khi lỗi và luôn dọn stack cùng volume bằng `if: always()`. Script local dùng project Compose tạm cùng cổng loopback khả dụng để bước dọn chỉ ảnh hưởng dữ liệu của lần kiểm thử. Dùng cấu hình mẫu trong môi trường test. Cache pip cho công cụ cài trên runner có khóa phụ thuộc vào hash của backend/requirements.txt và khai báo dev. Cache build image CD dùng BuildKit.

## Quyền, công cụ và file ngoài .github

- Hai workflow mặc định dùng `contents: read`. Chỉ job publish có thêm `packages: write`. Dùng GITHUB_TOKEN tự cấp cho run, không cần tạo PAT, secret hoặc repository variable. Quyền ghi package và visibility được kiểm tra trên GitHub khi publish lần đầu. [Hướng dẫn GitHub về publish image](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- Actions dự kiến gồm actions/checkout, actions/setup-python, docker/setup-buildx-action, docker/login-action, docker/metadata-action và docker/build-push-action. Khi triển khai sẽ đối chiếu từng release với SHA 40 ký tự, pin SHA, ghi comment phiên bản và lập bảng phiên bản thực dùng. Công cụ dev dự kiến gồm Ruff, pip-audit, actionlint và trình kiểm tra YAML. Giữ các thư viện runtime của backend.
- Sửa .pre-commit-config.yaml và pyproject.toml gốc. Giữ Ruff cùng hook nhẹ cho YAML, TOML, khoảng trắng và cuối file. Bỏ các hook Bun, frontend SDK, uv.lock, bot release cùng cấu hình dev thuần template đã hết người dùng.
- Thay scripts/test.sh và scripts/test-local.sh bằng scripts/ci-local.sh. Dọn scripts/generate-client.sh cùng hai script release trong scripts/ sau khi kiểm tra caller. README bổ sung badge CI và liên kết tới tài liệu này.
- Sau khi triển khai, kiểm tra tham chiếu cũ trong workflow và scripts, phân biệt tên cũ compose.yml với tên hợp lệ docker-compose.yml. Chạy actionlint, parse YAML và chạy từng job local. Sau push kiểm tra các check **trên head mới** của PR #5. Chỉ GitHub xác nhận cache của runner, quyền GHCR và digest đã publish. Branch protection nếu còn yêu cầu context cũ sẽ cần quản trị viên cập nhật. Workflow dùng pull_request_target ở nhánh đích cũng có thể còn hiệu lực trước khi main nhận thay đổi.

## Giả định và điểm cần duyệt

- Ruff 0.17.7 chạy chỉ đọc trên 31 file Python hiện tại. Bộ lint tối thiểu E4/E7/E9/F đạt. Kiểm tra định dạng báo **11 file cần format**, gồm revision 0001, models, schemas, sample_data, năm module API và hai file test. Quy định giữ nguyên các file này xung đột với việc yêu cầu format toàn backend và đạt ngay trên PR.
- **Đề xuất xin phép đúng một commit chỉ định dạng 11 file trên bằng Ruff.** Sẽ kiểm tra AST trước/sau và chạy lại pytest cùng migration. Nếu cần giữ nguyên byte của backend, phương án còn lại là duyệt ngoại lệ format có phạm vi rõ, chỉ áp dụng format bắt buộc cho file mới hoặc file thay đổi về sau. Phương án đó chưa đạt tiêu chí format toàn backend trên commit hiện tại.
- Bốn check bắt buộc là lint, test, migration và smoke. Audit luôn được ghi nhận và không chặn merge. Việc push nhánh cập nhật #5 thuộc giai đoạn sau khi duyệt. Việc merge main, tạo tag phát hành và đổi cài đặt repo do chủ repo quyết định.

## Mở rộng: deploy

Ở giai đoạn sau, máy LAB có thể lấy image theo digest đã publish bằng Docker Compose. Chủ repo sẽ chọn cơ chế SSH hoặc pull trực tiếp, tài khoản đọc package và cách rollback trước khi bổ sung bước triển khai.
