# Hệ thống Chấm bài tập Lập trình Python Tự động có Phản hồi Sư phạm bằng LLM

*Đồ án Chuyên ngành — Trường Đại học Công nghiệp Hà Nội (HaUI) · Nhóm 3 (Phan Quốc Bảo, Nguyễn Minh Hưởng, Đinh Hải Anh)*

---

## 1. Giới thiệu

Ứng dụng web hỗ trợ giảng dạy và thực hành lập trình Python theo quy trình khép kín, tách biệt hoàn toàn giữa **khối chấm điểm định lượng** (Judge0 Sandbox + harness cô lập) và **khối sinh phản hồi sư phạm** (LLM có kiểm soát hạn mức và kiểm duyệt đầu ra).

**Công nghệ chính:** FastAPI, SQLAlchemy 2.0, PostgreSQL 17, Alembic, Judge0, Pyodide (Web Worker), Jinja2, Docker Compose.

### Tính năng cho Sinh viên

- **Ngân hàng 36 bài tập / 288 ca kiểm thử:**
  - `P01–P20` (20 bài viết hàm), `D01–D06` (6 bài săn lỗi — Debugging), `PS01–PS06` (6 bài sắp xếp khối lệnh — Parsons), `IO01–IO04` (4 bài vào/ra chuẩn `stdin/stdout`).
  - Mỗi bài gồm 3 test công khai + 5 test ẩn (tổng 108 test công khai và 180 test ẩn). Dữ liệu test ẩn không bao giờ lộ ra API, giao diện hay prompt LLM.
  - Phân nhóm theo 4 mức độ khó (`L1–L4`) và 6 chủ đề; kèm khảo sát chẩn đoán đầu kỳ 8 câu và các mô-đun đọc hiểu vết chạy (không khóa bài, không trừ XP khi dùng gợi ý AI).
- **Chạy thử trực tiếp trên trình duyệt (Pyodide Web Worker):** Chạy thử ví dụ công khai hoặc dữ liệu tự nhập (`stdin` / đối số JSON), hỗ trợ nút dừng tức thì và giới hạn thời gian thực thi Python 5 giây.
- **Gợi ý sư phạm phân tầng KM / KH có kiểm soát:**
  - Lượt 1 cấp mức **KM** (chẩn đoán nguyên nhân lỗi, không đưa mã sửa).
  - Lượt 2–3 cấp mức **KH** (định hướng cách xử lý kèm lịch sử các gợi ý trước trong `<previous_hints>`).
  - Hạn mức mặc định tối đa 3 lượt/sinh viên/bài, `cooldown` 120 giây; lỗi dịch vụ AI hoặc vi phạm kiểm duyệt được tự động hoàn tác và không trừ lượt.
  - Phòng vệ hai lớp: lọc Prompt Injection bằng `tokenize` ở đầu vào và **Output Guardrail** (biểu thức chính quy, kiểm tra biểu thức đáp án, Token Overlap) kèm cơ chế tự thử lại tối đa 2 lần (`HINT_MAX_RETRIES=2`) ở đầu ra.
- **Đường lui khi hết lượt AI & đánh giá gợi ý:** Cung cấp bài mẫu tương tự theo chủ đề, biểu mẫu gửi câu hỏi trực tiếp tới giảng viên và nút đánh giá chất lượng từng gợi ý (`Hữu ích` / `Chưa rõ`).

### Tính năng cho Giảng viên & Vận hành lớp học

- **Bảng điều khiển Giảng viên (`/ui/instructor`):** Giao bài tập tuần với chế độ **Luyện tập** (tùy chỉnh hạn mức AI 0–3) hoặc **Kiểm tra** (tắt AI riêng từng bài); thống kê lỗi phổ biến của lớp; cảnh báo sớm sinh viên bế tắc; phản hồi câu hỏi hỗ trợ từ sinh viên.
- **Quản lý danh sách & ngân hàng đề:** Nhập sinh viên từ CSV, xuất bảng điểm theo tuần định dạng CSV (UTF-8 BOM, chống formula injection) và soạn bài tập mới (tự kiểm chứng `reference_code` qua subprocess trước khi lưu).
- **Sẵn sàng tải lớp 50 sinh viên:** `grading-worker` và `hint-worker` đa luồng (`FOR UPDATE SKIP LOCKED` kèm `claim_token`/lease), `HeartbeatThread` chạy nền, chỉ mục tổng hợp PostgreSQL (`0009`), tách giới hạn đăng nhập sai theo tài khoản (`5`) và IP NAT phòng máy (`150`).
- **Bảo mật production (`AUTH_MODE=session`):** Mật khẩu `scrypt`, cookie `HttpOnly + Secure + SameSite=Lax` ký HMAC-SHA256, `X-CSRF-Token`, thu hồi phiên qua `session_version`, CSP nghiêm ngặt và phân quyền RBAC (`student` / `instructor`).

---

## 2. Kiến trúc hệ thống

### Luồng xử lý tổng thể

```text
Trình duyệt (Web UI / Pyodide Web Worker) / API Client
        |
        v
FastAPI (api) -------------------------------------> PostgreSQL 17 (14 bảng)
  |   |   |                                            | lưu bài tập, test case, bài nộp,
  |   |   +--> Xác thực phiên, CSRF, RBAC SV/GV        | kết quả chấm, hạn mức, bài tập tuần
  |   +------> Kiểm tra quota, dựng HintContextV1      | và yêu cầu hỗ trợ
  v
Hàng đợi PostgreSQL (FOR UPDATE SKIP LOCKED)
  |                          |
  v                          v
grading-worker (đa luồng)  hint-worker (đa luồng)
  |                          |
  | Harness Base64 + Nonce   | Prompt KM/KH + Input Filter
  | Judge0 Batch/Polling     | LLM Adapter + Output Guardrail
  v                          v
Judge0 Sandbox             LLM Provider (api_demo | colab_qwen | fake)
```

### Sơ đồ quan hệ thực thể (ER Diagram — 14 bảng)

```mermaid
erDiagram
    STUDENT ||--o{ SUBMISSION : "nộp mã"
    STUDENT ||--o{ HELP_QUOTA : "có hạn mức"
    STUDENT ||--o{ HINT_REQUEST : "yêu cầu gợi ý"
    STUDENT ||--o{ PLACEMENT_ATTEMPT : "khảo sát đầu kỳ"
    STUDENT ||--o{ CONCEPT_ATTEMPT : "kiểm tra khái niệm"
    STUDENT ||--o{ ASSIGNMENT : "tạo bài tập tuần"
    STUDENT ||--o{ HELP_ESCALATION : "gửi/phản hồi hỗ trợ"
    PROBLEM ||--o{ TEST_CASE : "chứa 8 test"
    PROBLEM ||--o{ SUBMISSION : "thuộc bài"
    PROBLEM ||--o{ HELP_QUOTA : "theo dõi theo bài"
    PROBLEM ||--o{ ASSIGNMENT_PROBLEM : "được giao"
    PROBLEM ||--o{ HELP_ESCALATION : "liên quan bài"
    ASSIGNMENT ||--o{ ASSIGNMENT_PROBLEM : "gồm các bài"
    SUBMISSION ||--o{ GRADING_RUN : "khởi tạo chấm"
    SUBMISSION ||--o{ HINT_REQUEST : "làm ngữ cảnh"
    SUBMISSION ||--o{ HELP_ESCALATION : "đính kèm mã"
    GRADING_RUN ||--o{ TEST_RESULT : "ghi kết quả"
    GRADING_RUN ||--o{ HINT_REQUEST : "bằng chứng lỗi"
    HELP_QUOTA ||--o{ HINT_REQUEST : "kiểm soát lượt"
```

### Lược đồ 14 bảng PostgreSQL (Alembic `0001` → `0010`)

| STT | Tên bảng | Khóa / Ràng buộc chính | Vai trò |
| :---: | :--- | :--- | :--- |
| 1 | `student` | `PK: id`, `UNIQUE: login_name`, `CHECK: role` | Tài khoản sinh viên/giảng viên, mật khẩu `scrypt`, `session_version`, lớp học. |
| 2 | `problem` | `PK: id`, `UNIQUE: slug`, `CHECK: difficulty_level, exercise_type, io_mode` | Đề bài, `reference_code`, metadata sư phạm (`L1–L4`, `coding`/`debugging`/`parsons`, `function`/`stdio`), hạn mức ghi đè. |
| 3 | `test_case` | `PK: id`, `FK: problem_id`, `UNIQUE: (problem_id, test_version, test_index)` | 288 ca kiểm thử phân tách `is_public` (công khai / ẩn). |
| 4 | `submission` | `PK: id`, `FK: student_id, problem_id`, `INDEX: (student_id, problem_id)` | Bản chụp (snapshot) bất biến mã nguồn sinh viên mỗi lần nộp. |
| 5 | `grading_run` | `PK: id`, `FK: submission_id`, `CHECK: status, all_passed` | Trạng thái lượt chấm (`queued`, `running`, `completed`, `technical_error`) và kết luận tổng hợp. |
| 6 | `test_result` | `PK: id`, `FK: grading_run_id, test_case_id`, `INDEX: (grading_run_id, status)` | Kết quả từng ca kiểm thử, thời gian chạy, token Judge0 và tóm tắt lỗi. |
| 7 | `help_quota` | `PK: (student_id, problem_id)`, `CHECK: 0 <= used_count <= 3` | Quản lý hạn mức gợi ý đã dùng và mốc `next_allowed_at` cho cooldown. |
| 8 | `hint_request` | `PK: id`, `UNIQUE: (student_id, request_key)`, `Partial Unique Index` | Lịch sử gợi ý KM/KH, trạng thái xử lý, lease worker, log guardrail và đánh giá sinh viên. |
| 9 | `worker_heartbeat` | `PK: worker_name` | Nhịp tim của `grading-worker` và `hint-worker` phục vụ kiểm tra `/health/ready`. |
| 10 | `placement_attempt` | `PK: id`, `FK: student_id` | Kết quả khảo sát chẩn đoán kiến thức đầu kỳ 8 câu. |
| 11 | `concept_attempt` | `PK: id`, `FK: student_id` | Kết quả các mô-đun kiểm tra đọc hiểu vết chạy và khái niệm. |
| 12 | `assignment` | `PK: id`, `UNIQUE: slug`, `CHECK: mode IN ('practice','exam')` | Bài tập tuần do giảng viên giao kèm cấu hình bật/tắt AI riêng. |
| 13 | `assignment_problem` | `PK: (assignment_id, problem_id)` | Bảng nối bài tập tuần với danh sách bài, thứ tự và thang điểm. |
| 14 | `help_escalation` | `PK: id`, `FK: student_id, problem_id, submission_id` | Hàng đợi câu hỏi sinh viên gửi trực tiếp cho giảng viên và phản hồi. |

### Giao diện Web & Nhóm REST API chính

| Đường dẫn Web | Đối tượng | Chức năng |
| :--- | :--- | :--- |
| `/ui/dashboard` | Sinh viên | Tiến độ học tập, bài tập tuần, bài đề xuất và thống kê theo độ khó / chủ đề. |
| `/ui/problems` | Sinh viên | Kho 36 bài tập có bộ lọc độ khó, dạng bài, kiểu I/O và chủ đề. |
| `/ui/problems/{slug}` | Sinh viên | Đề bài, trình soạn thảo / Parsons, Pyodide Web Worker, kết quả chấm, gợi ý KM/KH, bài mẫu và form hỏi giảng viên. |
| `/ui/placement` | Sinh viên | Khảo sát chẩn đoán đầu kỳ và mô-đun đọc hiểu vết chạy. |
| `/ui/history` | Sinh viên | Lịch sử bài nộp và gợi ý KM/KH đã lưu. |
| `/ui/instructor` | Giảng viên | Quản lý bài tập tuần, lỗi phổ biến, cảnh báo SV bế tắc, trả lời hỗ trợ, nhập/xuất CSV và soạn đề mới. |
| `/login` | Tất cả | Đăng nhập khi bật `AUTH_MODE=session`. |
| `/docs` | Phát triển | OpenAPI / Swagger (tự động tắt khi `APP_ENV=production`). |

| Nhóm API | Endpoint tiêu biểu |
| :--- | :--- |
| Sức khỏe | `GET /health`, `GET /health/ready` |
| Xác thực | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| Bài tập & Chấm bài | `GET /api/problems`, `GET /api/problems/{slug}`, `POST /api/submissions`, `GET /api/submissions/{id}/grading-runs/{run_id}`, `GET /api/submissions` |
| Gợi ý & Hỗ trợ | `POST /api/submissions/{id}/hints`, `POST /api/hint-requests`, `GET /api/hint-requests/{id}`, `GET /api/problems/{slug}/hints`, `POST /api/hint-requests/{id}/feedback`, `POST /api/problems/{slug}/escalate` |
| Học tập | `GET /api/learning/profile`, `GET /api/learning/assignments`, `POST /api/learning/placement`, `POST /api/learning/concept/{module_key}` |
| Giảng viên (RBAC) | `GET /api/instructor/dashboard`, `POST /api/instructor/assignments`, `PATCH /api/instructor/assignments/{id}`, `GET /api/instructor/assignments/{id}/export-grades.csv`, `POST /api/instructor/students/import-csv`, `POST /api/instructor/problems`, `POST /api/instructor/escalations/{id}/reply` |

### Cấu trúc thư mục

```text
.github/workflows/    Quy trình CI (PostgreSQL 17, Alembic, pytest, Docker build)
alembic/              Chuỗi migration PostgreSQL (0001 -> 0010)
app/api/              Router FastAPI (auth, problems, submissions, hints, learning, instructor)
app/benchmark/        Công cụ đánh giá ngoại tuyến M1–M5 và xuất phiếu chấm rubric
app/hint_context/     Trích xuất ngữ cảnh lỗi đã lọc bí mật (HintContextV1)
app/hints/            Adapter LLM, Prompt KM/KH, Input/Output Guardrail, chẩn đoán lỗi & quota service
app/instructor/       Dịch vụ quản lý bài tập tuần, phân tích lớp, nhập/xuất CSV và soạn đề
app/judging/          Judge0 client, C-Level Audit-Hook Vault harness, comparator và grading service
app/learning/         Khảo sát đầu kỳ, mô-đun đọc hiểu, bài mẫu theo chủ đề và engine theo dõi tiến độ
app/models/           SQLAlchemy 2.0 models (14 bảng quan hệ)
app/problems/         Ngân hàng 36 bài tập Python và 288 ca kiểm thử
app/templates/        Giao diện Jinja2
app/static/           CSS và JavaScript (auth, problem, placement, instructor, pyodide-sandbox)
app/web/              Route HTML
docs/                 Hướng dẫn kiến trúc, triển khai production và đặc tả HintContextV1
scripts/              Script kiểm tra harness, guardrail, Judge0, tạo tài khoản và chạy benchmark
tests/                Bộ kiểm thử tự động (unit, security, guardrail, classroom load, integration)
```

---

## 3. Hướng dẫn cài đặt, khởi chạy & kiểm thử

### 3.1. Chuẩn bị file cấu hình (`.env`)

```bash
cp .env.example .env
```

Các biến cấu hình chính:
- `DATABASE_URL`: chuỗi kết nối PostgreSQL 17.
- `JUDGE0_BASE_URL`, `JUDGE0_LANGUAGE_ID`: địa chỉ instance Judge0 và ID ngôn ngữ Python 3.12 (ví dụ `100` trên Judge0 CE).
- `LLM_MODE`: chọn `api_demo` (REST API tương thích OpenAI), `colab_qwen` (`Qwen2.5-Coder-7B-Instruct`), `fake` (chạy thử ngoại tuyến không cần API key) hoặc `disabled`.
- `HINT_MAX_QUOTA=3`, `HINT_COOLDOWN_SECONDS=120`, `HINT_MAX_RETRIES=2`, `HINT_EXECUTION_MODE=sync|worker`.
- `PYODIDE_INDEX_URL`: có thể trỏ về máy chủ nội bộ trong mạng LAN phòng máy.

Khi dùng `LLM_MODE=api_demo` nhưng chưa khai báo `LLM_API_KEY`, yêu cầu gợi ý sẽ trả về `llm_api_key_not_configured` và không trừ lượt. Để thử nghiệm toàn bộ giao diện không cần API key, đặt `LLM_MODE=fake`.

### 3.2. Khởi chạy bằng Docker Compose

```bash
docker compose --profile test --profile grading build
docker compose up -d db
docker compose run --rm test
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.seed
docker compose up -d api
docker compose --profile grading up -d worker
```

### 3.3. Khởi chạy cục bộ (Python 3.12 + PostgreSQL)

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.lock && pip install --no-deps .

alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Khởi chạy tiến trình nền ở cửa sổ khác (khi cần chấm bài thật qua Judge0 hoặc xử lý gợi ý bất đồng bộ):

```bash
python -m app.worker --idle-seconds 1
python -m app.hint_worker --idle-seconds 1
```

### 3.4. Tài khoản mẫu sau khi seed

- `gv01`: tài khoản giảng viên (`role=instructor`).
- `demo` và `sv01`–`sv50`: 51 tài khoản sinh viên phòng máy (`role=student`).
- Ở chế độ `AUTH_MODE=demo`, giao diện hỗ trợ chuyển nhanh góc nhìn `SV <-> GV` hoặc gửi header `X-Student-Login` / cookie `student_login`.

### 3.5. Kiểm thử & công cụ kỹ thuật

```bash
# Chạy toàn bộ bộ test tự động (test cần PostgreSQL tự bỏ qua khi chưa kết nối DB)
python -m pytest

# Kiểm tra tính toàn vẹn 36 bài / 288 test case
python tests/test_problem_catalog.py

# Kiểm chứng harness cô lập (mã đúng/sai, lỗi cú pháp, stdout JSON giả, sys.exit, monkey-patch, traceback)
python -m scripts.poc_mbpp_harness

# Kiểm chứng lọc Prompt Injection, Output Guardrail và cơ chế retry
python -m scripts.poc_guardrail_and_injection

# Kiểm tra kết nối Judge0 và giới hạn bộ nhớ
python -m scripts.poc_judge0_memory

# Chạy benchmark ngoại tuyến (fake | api_demo | colab_qwen)
python -m scripts.run_benchmark_m1_m5 --mode fake --limit 20 --output-dir artifacts/benchmark
```

---

## 4. Tài liệu kỹ thuật

- [`docs/implementation-guide.md`](docs/implementation-guide.md): Mô tả chi tiết kiến trúc và các mô-đun mã nguồn.
- [`docs/production-deployment.md`](docs/production-deployment.md): Hướng dẫn triển khai production, reverse proxy, HTTPS, backup và rollback.
- [`docs/hint-context-v1.md`](docs/hint-context-v1.md): Hợp đồng dữ liệu `HintContextV1` giữa bộ chấm và bộ sinh gợi ý.
