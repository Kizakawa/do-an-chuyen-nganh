# Hướng dẫn triển khai hệ thống chấm bài Python & phản hồi sư phạm LLM

Tài liệu này mô tả cấu trúc mã nguồn, trách nhiệm các mô-đun và quy ước kiến trúc của toàn bộ hệ thống.

## 1. Phạm vi hệ thống

Ứng dụng hỗ trợ thực hành và giảng dạy lập trình Python theo hai vai trò (**Sinh viên** và **Giảng viên**):

- Nhận bài làm Python ở cả chế độ **viết hàm (`function`)** lẫn **vào/ra chuẩn (`stdio` — `input()`/`print()`)**, lưu snapshot bất biến và chấm cô lập trên **Judge0** qua hàng đợi PostgreSQL.
- Cho phép sinh viên chạy thử ví dụ và dữ liệu tự nhập trực tiếp tại trình duyệt thông qua **Pyodide Web Worker** có nút hủy ngang và giới hạn 5 giây thực thi.
- Khi bài nộp đã chấm xong (`completed`), chưa đạt toàn bộ test (`all_passed=false`) và sinh viên chủ động yêu cầu gợi ý (tại bài tập không tắt AI), hệ thống kiểm tra hạn mức (`help_quota`), dựng `HintContextV1` đã lọc bí mật, đóng gói Prompt theo mức **KM** (lượt 1) hoặc **KH** (lượt 2–3), gọi mô hình ngôn ngữ lớn qua `LLMServiceInterface` và kiểm duyệt qua **Output Guardrail** trước khi lưu và trừ lượt.
- Cung cấp bảng điều khiển giảng viên để giao bài tập tuần (`practice`/`exam`), theo dõi lỗi phổ biến, phản hồi câu hỏi sinh viên sau khi hết lượt AI, nhập danh sách CSV, xuất điểm CSV và soạn đề mới có kiểm chứng tự động `reference_code`.

## 2. Quy ước kiến trúc

Luồng phụ thuộc được giữ theo một chiều:

```text
API / Giao diện Web -> Service nghiệp vụ -> Repository / Judge0 client / LLM Adapter
                                         -> PostgreSQL (14 bảng)
```

Mã sinh viên không bao giờ được chạy trực tiếp trong tiến trình FastAPI. Mô hình ngôn ngữ lớn (LLM) chỉ diễn giải bằng chứng lỗi đã xác minh, không tự quyết định trạng thái đúng/sai của bài nộp (theo Phung et al., 2023).

## 3. Nền tảng ứng dụng và cơ sở dữ liệu

| Đường dẫn | Trách nhiệm |
| --- | --- |
| `app/main.py` | Khởi tạo FastAPI, middleware bảo mật/rate-limit, đăng ký router API và giao diện web. |
| `app/config.py` | Đọc và kiểm tra cấu hình từ biến môi trường (`.env`) kèm fail-fast cho production. |
| `app/database.py` | Khởi tạo SQLAlchemy engine, connection pool và session PostgreSQL. |
| `app/security.py`, `app/security_headers.py`, `app/rate_limit.py` | Băm mật khẩu `scrypt`, session HMAC-SHA256, CSRF, CSP và giới hạn tốc độ đăng nhập (tách theo tài khoản & IP NAT). |
| `app/heartbeat.py` | Ghi nhận nhịp tim nền (`HeartbeatThread`) vào bảng `worker_heartbeat` cho `/health/ready`. |
| `app/models/` | 14 SQLAlchemy models: `Student`, `Problem`, `TestCase`, `Submission`, `GradingRun`, `TestResult`, `HelpQuota`, `HintRequest`, `WorkerHeartbeat`, `PlacementAttempt`, `ConceptAttempt`, `Assignment`, `AssignmentProblem`, `HelpEscalation`. |
| `alembic/` | Chuỗi migration có phiên bản (`0001` → `0010`), kiểm chứng `upgrade → downgrade → upgrade` trong CI. |
| `app/seed.py` | Seed idempotent 36 bài tập, 288 test case, 4 bài tập tuần mẫu và 52 tài khoản (`gv01`, `demo`, `sv01`–`sv50`). |

## 4. Chấm bài cô lập & Worker đa luồng

| Đường dẫn | Trách nhiệm |
| --- | --- |
| `app/judging/harness.py` | Sinh runner C-Level Audit-Hook Vault cho chế độ `function` và `stdio`, mã hóa base64, gắn `nonce` chống giả mạo stdout và chống truy cập call stack. |
| `app/judging/judge0.py` | Giao tiếp Judge0 HTTP API (batch/polling token, giải mã base64, xử lý timeout và lỗi mạng). |
| `app/judging/comparison.py` | So sánh kết quả chặt kiểu JSON cho `function` và chuẩn hóa xuống dòng/khoảng trắng cuối dòng cho `stdio`. |
| `app/judging/service.py` | Claim lượt chấm bằng `FOR UPDATE SKIP LOCKED`, thực thi ngoài transaction và lưu kết quả. |
| `app/worker.py` | Worker chấm bài đa luồng (`WORKER_CONCURRENCY`) kèm `HeartbeatThread`. |

## 5. Ngân hàng bài tập, Học tập & Giảng viên

| Đường dẫn | Trách nhiệm |
| --- | --- |
| `app/problems/p01_sum_numbers.py`, `catalog.py`, `extended_catalog.py` | Ngân hàng 36 bài tập (`P01–P20`, `D01–D06`, `PS01–PS06`, `IO01–IO04`), tổng 288 ca kiểm thử (3 công khai + 5 ẩn mỗi bài) kèm `reference_code` và `wrong_samples`. |
| `app/learning/curriculum.py`, `engine.py` | Định nghĩa 4 mức độ khó (`L1–L4`), 6 chủ đề, khảo sát chẩn đoán đầu kỳ 8 câu, mô-đun đọc hiểu vết chạy, bài mẫu theo chủ đề và engine tổng hợp tiến độ. |
| `app/api/learning.py` | Endpoint `/api/learning/*` phục vụ dashboard, bài tập tuần, khảo sát và mô-đun khái niệm. |
| `app/instructor/service.py`, `app/api/instructor.py` | Dịch vụ và API RBAC cho giảng viên: thống kê lỗi lớp, cảnh báo SV bế tắc, quản lý bài tập tuần (bật/tắt AI), phản hồi hỗ trợ, nhập CSV SV, xuất điểm CSV UTF-8 BOM chống formula injection và soạn đề mới (tự kiểm chứng `reference_code`). |

## 6. Giao diện Web

- `/ui/dashboard`: Tiến độ học tập, bài tập tuần và bài đề xuất tiếp theo.
- `/ui/problems`: Danh sách 36 bài tập có bộ lọc độ khó, dạng bài, kiểu I/O và chủ đề.
- `/ui/problems/{slug}`: Đề bài, trình soạn thảo có đánh số dòng, giao diện sắp xếp Parsons, Pyodide Web Worker, bảng kết quả chấm, khung gợi ý KM/KH, đánh giá gợi ý, bài mẫu và form gửi câu hỏi cho giảng viên.
- `/ui/placement`: Khảo sát chẩn đoán đầu kỳ và mô-đun đọc hiểu vết chạy.
- `/ui/history`: Lịch sử snapshot mã nộp và gợi ý KM/KH đã lưu.
- `/ui/instructor`: Bảng điều khiển giảng viên (yêu cầu `role='instructor'`).

## 7. Mô-đun phản hồi sư phạm LLM, Guardrail & Hạn mức

| Đường dẫn | Trách nhiệm |
| --- | --- |
| `app/hint_context/schemas.py`, `service.py` | Hợp đồng `HintContextV1`, kiểm tra quyền sở hữu/điều kiện chấm và chọn tối đa `K=2` bằng chứng test công khai lỗi. |
| `app/hints/prompts.py` | System Prompt phiên bản hóa (`v1.0`) tách mức KM/KH; lọc Prompt Injection trong comment/chuỗi bằng `tokenize` và bọc dữ liệu trong thẻ XML. |
| `app/hints/guardrail.py` | Output Guardrail: chặn code block, định nghĩa hàm, câu lệnh `return`, đọc chép thuật toán/nhiều lệnh `print()`, biểu thức đáp án và Laplace-Smoothed Token Overlap. |
| `app/hints/diagnostics.py` | Dịch lỗi Python phổ biến (gồm `SyntaxError`, `EOFError`, `IndexError`...) sang tiếng Việt dễ hiểu. |
| `app/hints/adapters.py` | Adapter Pattern (`LLMServiceInterface`): `APIDemoAdapter`, `ColabQwenAdapter`, `FakeLLMAdapter`. |
| `app/hints/service.py`, `app/hint_worker.py` | Giao dịch hạn mức/cooldown (`SELECT FOR UPDATE`), chống gửi trùng bằng `request_key`, retry tối đa `N=2` ngoài transaction DB, chế độ bất đồng bộ `worker` đa luồng với lease/`claim_token`. |

## 8. Đánh giá Benchmark M1–M5 & Script PoC

| Đường dẫn | Trách nhiệm |
| --- | --- |
| `app/benchmark/evaluator.py` | Chạy benchmark ngoại tuyến, xuất `.jsonl`, phiếu chấm mù 2 giám khảo `.csv` và tính chỉ số `M1–M5` kèm hệ số đồng thuận `Cohen's Kappa`. |
| `scripts/poc_mbpp_harness.py` | Kiểm chứng harness `TC01–TC09` (mã đúng/sai, cú pháp, giả mạo stdout JSON, `sys.exit`, monkey-patch `json.dumps`, traceback). |
| `scripts/poc_guardrail_and_injection.py` | Kiểm chứng lọc Prompt Injection, Output Guardrail và cơ chế retry. |
| `scripts/poc_judge0_memory.py` | Kiểm tra `/languages`, `/config_info` và giới hạn bộ nhớ trên Judge0. |
| `scripts/run_benchmark_m1_m5.py` | CLI chạy batch benchmark (`--mode fake | api_demo | colab_qwen`) và tổng hợp điểm từ CSV chấm mù (`--score-csv`). |
| `scripts/run_judge0_catalog_acceptance.py` | Nghiệm thu danh mục bài tập qua PostgreSQL và Judge0 thật. |
