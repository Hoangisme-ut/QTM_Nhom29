# CI/CD cho RansomShield Lab

CI kiểm tra backend FastAPI trên PostgreSQL 16. CD publish image `ghcr.io/hoangisme-ut/qtm_nhom29/backend` sau khi CI của cùng commit đạt. Frontend chưa nằm trong pipeline.

## Pipeline

```mermaid
flowchart TD
    PR[PR vào main] --> CI[ci.yml]
    MAIN[Push main] --> CI
    MAIN --> CD[cd.yml]
    TAG[Push tag v*.*.*] --> CD
    CD --> VERIFY[Gọi ci.yml trên SHA của push]
    CI --> TESTS[lint, test, migration, smoke]
    CI --> AUDIT[audit advisory]
    VERIFY --> GATE{Bốn check bắt buộc đạt?}
    VERIFY --> AUDIT
    GATE -->|Có| IMAGE[Build và publish GHCR]
    GATE -->|Không| STOP[Dừng publish]
```

`ci.yml` nhận pull_request vào main, push main và workflow_call. `cd.yml` nhận push main và tag khớp `v*.*.*`. Job verify gọi workflow trong cùng commit bằng đường dẫn tương đối. Publish phụ thuộc trực tiếp vào verify. Cách này kiểm tra được cả một tag chưa từng có CI trên main. Theo hai trigger đã chọn, một push main có hai lượt CI, một độc lập và một do CD gọi. Concurrency tách theo workflow gọi và ref để hủy run cũ mà hai lượt này vẫn chạy độc lập. [Reusable workflows trên GitHub](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)

| Check trên PR | Tiêu chí | Chặn merge khi được chọn trong ruleset |
|---|---|---|
| lint | Ruff check và format toàn backend, parse năm file YAML, actionlint cho hai workflow | Có |
| test | Chạy đủ pytest bằng `python -m pytest -q` trong api | Có |
| migration | Chạy riêng test tạo database sạch, upgrade head, alembic check, so tập 15 tên bảng, downgrade base và upgrade lại | Có |
| smoke | HTTP 200 từ cổng host, đúng 15 thao tác OpenAPI, nhận JSON event qua WebSocket thực của Uvicorn | Có |
| audit | Job riêng trên mọi trigger, chạy pip-audit trên backend/requirements.txt, ghi kết quả vào summary và log | Tùy chọn, `continue-on-error: true` |

Ba job dùng Compose có runner độc lập. Mỗi job copy .env.example thành .env, build, chờ cả api và db healthy, in log khi lỗi và luôn chạy `docker compose down -v`. Healthcheck api gọi /health để chờ Uvicorn và kết nối DB. Điều này xử lý lỗi reset kết nối ở lần đầu gọi HTTP trên PR cũ. [Log Compose trước khi sửa](https://github.com/Hoangisme-ut/QTM_Nhom29/actions/runs/49125304498/job/151115587085)

## Publish và quyền

- Cả hai workflow mặc định có `contents: read`. Riêng publish có thêm `packages: write` và login GHCR bằng `github.actor` cùng `GITHUB_TOKEN` tự cấp. Repo không cần thêm PAT, secret hay variable.
- Buildx dùng context backend và backend/Dockerfile. Cache build dùng `type=gha` khi đọc và ghi. Runner lint và audit dùng cache pip với khóa theo hash backend/requirements.txt và file requirements tương ứng của công cụ CI.
- Mọi image nhận tag `sha-<short>`. Push main thêm `latest`. Ví dụ tag Git `v1.2.3` tạo tag image `1.2.3`. Metadata đã tắt chế độ tự gán latest cho SemVer. PR chỉ chạy kiểm tra. [Publish image lên GitHub Packages](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)

## Công cụ và phiên bản

| Action | Release | SHA pin trong workflow |
|---|---|---|
| actions/checkout | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| actions/setup-python | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| docker/setup-buildx-action | v4.4.1 | `f87e5991a6d7451dcb8d9637bfbc97413f497069` |
| docker/login-action | v4.8.0 | `8aa5831fb8d48d8f76594c7ddde61ae58019f550` |
| docker/metadata-action | v6.2.0 | `dc802804100637a589fabce1cb79ff13a1411302` |
| docker/build-push-action | v7.4.0 | `c3c9e263c25d99ce0380d002d59b67737d91b0dc` |

Ruff 0.17.7 và PyYAML 6.0.3 ở scripts/requirements-lint.txt. pip-audit 2.10.1 ở scripts/requirements-audit.txt. actionlint 1.7.12 chạy qua image có digest `sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667`. Hook nhẹ dùng pre-commit-hooks v6.0.0, SHA `3e8a8703264a2f4a69428a0aa4dcb512790b2c8c`. Hook Ruff dùng cùng requirements với CI. Dependabot kiểm tra hằng tuần ba hệ sinh thái GitHub Actions, pip và Docker.

## Chạy lại và đọc kết quả

Tại gốc repo, dùng Bash (Git Bash trên Windows), Docker Compose và uv. Script mặc định chạy toàn bộ, dùng project tạm, cấp cổng host tự động và dọn volume test khi kết thúc.

```bash
bash scripts/ci-local.sh
```

Để chẩn đoán riêng, dùng các lệnh sau. Các lệnh test, migration và smoke dùng stack đã khởi động, lint và audit chạy độc lập.

```bash
bash scripts/ci-local.sh lint
test -f .env || cp .env.example .env
docker compose up -d --build --wait
docker compose ps
bash scripts/ci-local.sh test
bash scripts/ci-local.sh migration
bash scripts/ci-local.sh smoke
bash scripts/ci-local.sh audit
```

Khi chạy từng bước, tạo .env từ .env.example nếu thư mục chưa có .env và dùng cùng cấu hình cho cả phiên. Nếu .env đã có cấu hình riêng, dùng `docker compose up -d --build --wait` để kiểm tra stack đó. Trong GitHub Actions, mở job đỏ rồi xem step đầu tiên thất bại. Với lỗi readiness, mở step logs và tìm trạng thái PostgreSQL, Alembic và Uvicorn. Với lỗi migration, log hiển thị revision và bước thuận/nghịch. Với audit, xem kết quả của step và bảng advisory trong log.

## Kết quả kiểm tra local

| Kiểm tra | Kết quả thực chạy |
|---|---|
| Format riêng trong commit c2dc383 | 11 file thay đổi. AST toàn bộ file .py của app và tests trong hai image có cùng SHA-256 `232ac06d50fcf2d9897ecc314e557ef0fbab0cb58130d3c77d8a5adcd2687e20`. Trước và sau commit đều đạt 23/23 test, gồm migration thuận/nghịch với revision 0001_ransomshield. |
| lint | Ruff đạt, 31 file thuộc phạm vi formatter đạt. Cả năm file YAML parse được, hai workflow qua actionlint. |
| test và migration | Pytest đạt 23/23, job migration chạy riêng đạt 1/1. Có một cảnh báo deprecation của Starlette TestClient dùng httpx. |
| smoke | /health trả 200, OpenAPI có 15 thao tác, WebSocket gửi EVT-00001. |
| audit | pip-audit báo “No known vulnerabilities found” tại thời điểm chạy trên Windows với Python 3.13. |
| Tham chiếu template | Đã quét workflow và scripts cho tên Compose cũ, công cụ frontend và các script bị xóa. |

Local kiểm tra được nội dung workflow và stack. Kết quả check trên PR cần đối chiếu ở SHA mới nhất. Quyền ghi GHCR, cache BuildKit và digest image cần một lượt CD thực trên main hoặc tag. [Checks của PR #5](https://github.com/Hoangisme-ut/QTM_Nhom29/pull/5/checks)

## Thiết lập thủ công trên GitHub

1. Trong Settings → Rules → Rulesets, sửa ruleset đang áp dụng cho main, bật **Require status checks to pass** và chọn `lint`, `test`, `migration`, `smoke` từ GitHub Actions sau khi chúng chạy lần đầu. Để audit ngoài danh sách bắt buộc. Tại lúc kiểm tra, main đã yêu cầu PR nhưng ruleset chưa có required status checks.
2. Repo có visibility public, mặc định quyền workflow là read. Giữ quyền tối thiểu này. Khi phát hành, xác nhận chính sách repo hoặc tổ chức cho phép job publish ghi Packages. Với package đã tồn tại, kiểm tra **Package settings → Manage Actions access** để repo có quyền Write nếu cần. Quyết định visibility của package tại Packages theo đối tượng được phép pull.
3. Sau khi merge main hoặc push tag phát hành, mở run CD, kiểm tra verify và publish, đối chiếu tag cùng digest tại Packages. Mọi thao tác phát hành và thay đổi ruleset thuộc quyền chủ repo.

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


## Mở rộng: deploy

Máy LAB có thể dùng Docker Compose pull image theo digest sau một lần publish đã xác minh. Khi bổ sung triển khai, chọn SSH hoặc pull trên máy LAB, cấp quyền đọc package nếu cần và giữ digest bản trước để rollback.
