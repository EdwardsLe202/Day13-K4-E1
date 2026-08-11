# Kế hoạch phân công nhóm — Day 13 AI Observability

## 1. Mục tiêu chung

Nhóm hoàn thành toàn bộ yêu cầu trong `README.md`, đạt tối đa các tiêu chí trong `RUBRIC.md`, tuân thủ `RULES.md` và nộp đúng cấu trúc trong `SUBMISSION.md`.

Nguyên tắc quan trọng nhất để tránh conflict: **mỗi file chỉ có một người sở hữu và chỉnh sửa**. Nếu cần thay đổi file của người khác, hãy mô tả yêu cầu trong PR/chat và để owner của file thực hiện.

## 2. Phân công và ownership

| Thành viên | Vai trò | File được quyền chỉnh sửa | Kết quả chính phải bàn giao |
|---|---|---|---|
| **Lê Nguyễn Minh Quang** | Logging & PII | `app/main.py`, `app/middleware.py`, `app/logging_config.py`, `app/pii.py`, `app/schemas.py`, `config/logging_schema.json`, `scripts/validate_logs.py`, `tests/test_pii.py`, `tests/test_validate_logs.py`, `tests/test_chat_observability.py` | JSON log hợp lệ, correlation ID xuyên suốt request, đủ metadata, không lộ PII, validator log đạt ít nhất 80/100 |
| **Trịnh Xuân Hóa** | Tracing & Prompt Versioning | `app/agent.py`, `app/tracing.py`, `app/prompt_management.py`, `tests/test_agent_prompt_trace.py`, `tests/test_prompt_management.py`, `tests/test_tracing_adapter.py` | Tối thiểu 10 traces; prompt v1/v2; metadata name/label/version; bằng chứng đổi label hoặc rollback |
| **Lê Duy Đông** | Metrics, Dashboard, SLO & Alert | `app/metrics.py`, `config/dashboard.yaml`, `config/slo.yaml`, `config/alert_rules.yaml`, `scripts/validate_dashboard.py`, `docs/alerts.md`, `tests/test_metrics.py`, `tests/test_dashboard_validator.py` | Dashboard đúng 6 panel, validator 6/6, SLO/threshold hợp lý, 3 alert và runbook hoàn chỉnh |
| **Trần Minh Hiển** | Incident, tích hợp, Report & Demo | `app/challenge.py`, `app/incidents.py`, `app/mock_llm.py`, `app/mock_rag.py`, `app/cli.py`, `scripts/inject_incident.py`, `scripts/load_test.py`, `tests/test_challenge_config.py`, `tests/test_cli_windows_encoding.py`, `submission/REPORT.md` | Điều tra challenge theo Metrics → Traces → Logs, tổng hợp report, kiểm thử tích hợp, chuẩn bị demo |

Các file tài liệu đề bài như `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`, `CHECKPOINTS.md`, `SETUP.md` và các file hướng dẫn còn lại được xem là **read-only**. Đặc biệt, **không ai được tạo lại hoặc chỉnh sửa `config/challenge.json`**.

## 3. Công việc chi tiết

### 3.1. Lê Nguyễn Minh Quang — Logging & PII

1. Hoàn thiện `CorrelationIdMiddleware`:
   - Xóa context cũ ở đầu mỗi request.
   - Dùng `x-request-id` hợp lệ từ request hoặc sinh ID dạng `req-<8 ký tự hex>`.
   - Bind correlation ID vào `structlog` context.
   - Trả lại `x-request-id` và `x-response-time-ms` trong response header.
2. Bind các trường `user_id_hash`, `session_id`, `feature`, `model`, `env` trong luồng `/chat`.
3. Đăng ký PII scrubber trước khi log được ghi ra file; rà soát email, số điện thoại Việt Nam, CCCD, thẻ thanh toán và các pattern bổ sung hợp lý.
4. Bảo đảm payload lỗi và preview cũng được redact, không log raw message hoặc raw user ID.
5. Bổ sung test cho correlation ID, metadata, PII và chạy validator log.

Tiêu chí hoàn thành:

- `/health` trả `ok: true`.
- Ít nhất hai request tạo hai correlation ID hợp lệ và response header khớp log.
- Log API có đủ enrichment fields.
- `python scripts/validate_logs.py` đạt ít nhất 80/100 và không còn PII leak.
- Test thuộc ownership của Quang đều pass.

Evidence dùng prefix riêng, ví dụ:

- `submission/evidence/quang-health.png`
- `submission/evidence/quang-correlation-log.png`
- `submission/evidence/quang-pii-redaction.png`
- `submission/evidence/quang-validate-logs.txt`

### 3.2. Trịnh Xuân Hóa — Tracing & Prompt Versioning

1. Kiểm tra tracing adapter hoạt động với Langfuse SDK hiện tại và fallback an toàn khi thiếu key.
2. Bảo đảm trace/generation có user hash, session, tags, model, token, cost và metadata `prompt_name`, `prompt_label`, `prompt_version`, `prompt_source`.
3. Trên Langfuse, tạo prompt `day13-chat` giữ đủ ba biến `feature`, `docs`, `message`:
   - Version 1: labels `baseline` và `production`.
   - Version 2: label `candidate`.
4. Chạy cùng một input với `baseline` và `candidate`; tạo tổng cộng tối thiểu 10 traces có metadata.
5. Chuyển `production` sang version 2, chạy thử, sau đó rollback về version 1 và lưu bằng chứng.
6. Bổ sung/hoàn thiện test cho prompt fallback và trace metadata.

Tiêu chí hoàn thành:

- Có ít nhất 10 traces có thể kiểm tra trên Langfuse.
- Có hai trace ID chứng minh hai version/label khác nhau.
- Trace hiển thị đúng prompt link và metadata bắt buộc.
- Có ảnh đổi label hoặc rollback.
- Test thuộc ownership của Hóa đều pass.

Evidence dùng prefix riêng, ví dụ:

- `submission/evidence/hoa-trace-list.png`
- `submission/evidence/hoa-trace-waterfall.png`
- `submission/evidence/hoa-prompt-versions.png`
- `submission/evidence/hoa-prompt-rollback.png`
- `submission/evidence/hoa-trace-ids.txt`

### 3.3. Lê Duy Đông — Metrics, Dashboard, SLO & Alert

1. Kiểm tra metric latency P50/P95/P99, traffic, error, cost, tokens và quality được tính đúng.
2. Giữ `data/logs.jsonl` làm nguồn chuẩn và dựng đúng 6 panel theo `config/dashboard.yaml`:
   - Latency
   - Traffic
   - Errors
   - Cost
   - Tokens
   - Quality
3. Mỗi panel phải thể hiện đúng event/field, phép tổng hợp, đơn vị và threshold; time range 60 phút, refresh 15–30 giây.
4. Hoàn thiện SLO trong `config/slo.yaml` với lý do chọn mục tiêu.
5. Thay toàn bộ `TODO` trong `config/alert_rules.yaml`; hoàn thiện 3 runbook trong `docs/alerts.md`. Alert phải dựa trên triệu chứng/SLO, không dựa trực tiếp vào tên implementation nội bộ.
6. Chạy validator và test dashboard/metrics.

Tiêu chí hoàn thành:

- `python scripts/validate_dashboard.py` in ra `HỢP LỆ: 6/6 panel`.
- Ảnh dashboard nhìn rõ tên panel, time range, đơn vị và threshold.
- Dashboard thay đổi đúng hướng khi chạy practice `rag_slow`.
- 3 alert có severity, condition, owner và runbook tương ứng.
- Test thuộc ownership của Đông đều pass.

Evidence dùng prefix riêng, ví dụ:

- `submission/evidence/dong-dashboard-baseline.png`
- `submission/evidence/dong-dashboard-rag-slow.png`
- `submission/evidence/dong-validate-dashboard.txt`
- `submission/evidence/dong-alerts-runbook.png`

### 3.4. Trần Minh Hiển — Incident, tích hợp, Report & Demo

1. Chỉ sử dụng challenge chính thức đã được Lab Coach release; không sửa `config/challenge.json`.
2. Sau khi ba phần nền tảng đã sẵn sàng:
   - Chạy `python scripts/inject_incident.py`.
   - Chạy `python scripts/load_test.py --challenge --concurrency 5`.
   - Xác định triệu chứng từ dashboard/metrics.
   - Mở trace liên quan để tìm span bất thường.
   - Dùng correlation ID tìm log line chứng minh root cause.
   - Ghi fix action và preventive measure.
   - Tắt incident sau khi thu thập xong evidence.
3. Nhận nội dung bàn giao từ ba thành viên và là **người duy nhất chỉnh sửa `submission/REPORT.md`**.
4. Ghi rõ nhiệm vụ cá nhân và commit/PR của từng thành viên trong mục đóng góp cá nhân.
5. Chạy kiểm tra tích hợp cuối và chuẩn bị demo theo luồng Metrics → Traces → Logs → Root cause → Fix.

Tiêu chí hoàn thành:

- Incident conclusion có metric cụ thể, trace ID và log/correlation ID cụ thể.
- `submission/REPORT.md` không còn mục trống và mọi đường dẫn evidence đều mở được.
- `python -m pytest -q`, `python scripts/validate_logs.py` và `python scripts/validate_dashboard.py` đều pass/đạt yêu cầu.
- Repo không chứa `.env`, secret, raw PII hoặc log sinh ra cục bộ.
- Có repository URL và commit SHA cuối.

Evidence dùng prefix riêng, ví dụ:

- `submission/evidence/hien-challenge-metric.png`
- `submission/evidence/hien-challenge-trace.png`
- `submission/evidence/hien-challenge-log.png`
- `submission/evidence/hien-final-tests.txt`

## 4. Quy tắc làm Git để không conflict

Mỗi người tạo một branch riêng từ cùng commit trên `main`:

```text
feat/quang-logging-pii
feat/hoa-tracing-prompts
feat/dong-dashboard-slo
feat/hien-incident-report
```

Quy tắc phối hợp:

1. Không chỉnh file ngoài ownership, kể cả chỉ sửa format hoặc typo.
2. Không commit `.env`, `data/logs.jsonl`, secret, API key hoặc ảnh/log chứa raw PII.
3. Không dùng tên evidence chung như `result.png`; luôn dùng prefix `quang-`, `hoa-`, `dong-`, `hien-`.
4. Chỉ Hiển chỉnh `submission/REPORT.md`. Ba thành viên còn lại bàn giao cho Hiển:
   - Kết quả validator/test.
   - Đường dẫn evidence.
   - Trace ID hoặc correlation ID liên quan.
   - Link commit/PR.
   - 2–3 câu “điều đã học”.
5. Nếu cần thay đổi interface giữa hai module, hai người thống nhất contract trước; owner file thực hiện thay đổi và thông báo commit SHA cho người còn lại.
6. Mỗi commit chỉ chứa một nhóm thay đổi có ý nghĩa; thông điệp gợi ý:
   - `feat(logging): add correlation context and PII redaction`
   - `feat(tracing): attach managed prompt metadata to traces`
   - `feat(dashboard): complete SLO alerts and runbooks`
   - `docs(report): add incident evidence and contributions`

Thứ tự merge đề xuất:

1. Quang — logging/PII, vì log là nguồn cho dashboard và incident.
2. Hóa — tracing/prompt metadata.
3. Đông — dashboard/SLO/alert sau khi có log baseline hợp lệ.
4. Hiển — incident/report và kiểm tra tích hợp cuối.

Do ownership không chồng lấn, Hóa và Đông vẫn có thể làm song song trong lúc Quang hoàn thiện logging; chỉ hoãn bước thu evidence runtime đến khi branch logging đã được merge.

## 5. Timeline 4 giờ và checkpoint

| Thời gian | Quang | Hóa | Đông | Hiển | Gate chung |
|---|---|---|---|---|---|
| 0:00–0:30 | Setup, baseline log | Setup Langfuse, baseline trace | Đọc contract, chạy validator baseline | Chạy health/load test, chuẩn bị checklist report | API chạy và có baseline |
| 0:30–1:30 | Hoàn thiện logging/PII và test | Kiểm tra tracing, tạo prompt v1/v2 | Hoàn thiện metrics, SLO, alert/runbook | Kiểm tra scripts/challenge flow, không sửa challenge | Log validator ≥ 80/100 |
| 1:30–2:30 | Hỗ trợ xác minh log, chốt evidence | Tạo ≥10 traces, label/rollback, chốt evidence | Dựng 6 panel, validator, chốt evidence | Chuẩn bị mapping metric/trace/log | Trace và dashboard đạt yêu cầu |
| 2:30–3:30 | Hỗ trợ tra log theo correlation ID | Hỗ trợ tìm trace/span | Hỗ trợ đọc metric/dashboard | Chạy và điều tra challenge, thu evidence | Có root cause kèm bằng chứng |
| 3:30–4:00 | Bàn giao commit và phần đã học | Bàn giao trace ID/commit | Bàn giao dashboard/commit | Tổng hợp report, chạy test, demo | Repo sẵn sàng nộp |

## 6. Checklist tích hợp trước khi nộp

- [ ] Tất cả `TODO` thuộc phần cần hoàn thiện trong `app/` và `config/` đã được xử lý.
- [ ] `/health` trả `ok: true`.
- [ ] `python -m pytest -q` pass.
- [ ] `python scripts/validate_logs.py` đạt ít nhất 80/100, mục tiêu 100/100.
- [ ] Có tối thiểu 10 traces với metadata.
- [ ] Có prompt v1/v2 và bằng chứng label/rollback.
- [ ] `python scripts/validate_dashboard.py` báo 6/6 panel.
- [ ] Dashboard có time range, đơn vị, threshold/SLO line.
- [ ] 3 alert và 3 runbook hoàn chỉnh.
- [ ] Challenge được giải thích bằng Metrics → Traces → Logs.
- [ ] Mọi kết luận incident có metric, trace ID hoặc log line cụ thể.
- [ ] `submission/REPORT.md` đầy đủ và dẫn đúng evidence.
- [ ] Mỗi thành viên có commit/PR riêng, khớp phần khai báo trong report.
- [ ] Không commit `.env`, secret, raw PII, `.venv/`, cache hoặc `data/logs.jsonl`.
- [ ] `config/challenge.json` không bị chỉnh sửa.
- [ ] `git status --short` sạch trước khi lấy commit SHA cuối.

## 7. Phân công phần demo và câu hỏi cá nhân

- **Quang:** demo correlation ID và PII redaction; chuẩn bị giải thích structured logging, contextvars và vì sao phải scrub trước khi ghi log.
- **Hóa:** demo trace waterfall và prompt rollback; chuẩn bị giải thích trace/span, prompt label/version và fallback.
- **Đông:** demo dashboard/SLO/alert; chuẩn bị giải thích P50/P95/P99, error rate, threshold và runbook.
- **Hiển:** dẫn luồng incident end-to-end và kết luận root cause; chuẩn bị giải thích cách nối metric, trace, log với fix/preventive measure.

Mỗi người phải tự trình bày được phần mình làm vì rubric có 40 điểm cá nhân cho mức độ hiểu bài và bằng chứng đóng góp.
