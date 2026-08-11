# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

| Trường | Giá trị |
|---|---|
| Tên nhóm | Day13-K4-E1 |
| Repository | https://github.com/EdwardsLe202/Day13-K4-E1 |
| Commit SHA cuối trên `main` | `f5d1d7b` |
| Commit report / incident | [`7f71fd4`](https://github.com/EdwardsLe202/Day13-K4-E1/commit/7f71fd4) trên `feat/hien-incident-report` |

| Thành viên | Vai trò |
|---|---|
| Lê Nguyễn Minh Quang | Logging & PII |
| Trịnh Xuân Hóa | Tracing & Prompt Versioning |
| Lê Duy Đông | Metrics, Dashboard, SLO & Alert |
| Trần Minh Hiển | Incident, tích hợp, Report & Demo |

`config/challenge.json` không bị chỉnh sửa. Repo không chứa `.env`, secret hay PII thô.

## 2. Kết quả kỹ thuật

| Kiểm tra | Kết quả | Evidence |
|---|---|---|
| `validate_logs.py` | Correlation ID và PII đạt; **0 PII leak**. File `data/logs.jsonl` local còn log cũ (trước khi merge logging) nên lần chạy sau cùng in 50/100 — không phản ánh code hiện tại | [validate-logs.png](evidence/validate-logs.png), [correlation-pii-log.jsonl](evidence/correlation-pii-log.jsonl) |
| Số traces trên Langfuse | **≥ 10** (ảnh list khoảng 62) | [trace-list.png](evidence/trace-list.png) |
| PII còn lộ | **0** | [pii-redaction.png](evidence/pii-redaction.png) |
| Dashboard | **6/6 panel** hợp lệ | [validate-dashboard.txt](evidence/validate-dashboard.txt) |
| `pytest` | 37 passed (sau test challenge/incident) | [tests.txt](evidence/tests.txt), [tests.png](evidence/tests.png), [hien-final-tests.txt](evidence/hien-final-tests.txt) |
| Health | `ok: true` | [health.png](evidence/health.png) |

Nguồn 6 panel: `data/logs.jsonl` theo [config/dashboard.yaml](../config/dashboard.yaml). Ảnh runtime: [dashboard-baseline.png](evidence/dashboard-baseline.png), [dashboard-rag-slow.png](evidence/dashboard-rag-slow.png).

## 3. Logging và tracing

**Correlation ID.** Mỗi request API có ID dạng `req-` + 8 ký tự hex, gắn vào log và header. Ví dụ từ evidence Quang: `req-e2fbe320`, `req-fa10697b`, `req-4619050d`.

- Ảnh: [correlation-log.png](evidence/correlation-log.png)
- Log mẫu: [correlation-pii-log.jsonl](evidence/correlation-pii-log.jsonl)

**PII.** Email, số điện thoại Việt Nam và số thẻ bị thay bằng `[REDACTED_EMAIL]`, `[REDACTED_PHONE_VN]`, `[REDACTED_CREDIT_CARD]` trước khi ghi file. User ID chỉ xuất hiện dạng `user_id_hash`.

- Ảnh: [pii-redaction.png](evidence/pii-redaction.png)

**Trace waterfall.** [trace-waterfall.png](evidence/trace-waterfall.png) — trace `run` khoảng **2.65 giây**, metadata `prompt_name=day13-chat`, `prompt_label=production`, `prompt_version=1`, `prompt_source=langfuse`.

**Span đáng chú ý.** Span gốc `run` chiếm gần như toàn bộ thời gian request. Trong `LabAgent.run()` đó là `retrieve()` rồi mới gọi FakeLLM (~0.15s). 2.65s khớp `time.sleep(2.5)` khi bật `rag_slow`, không phải tăng token/cost và không phải lỗi.

## 4. Prompt versioning

Prompt managed trên Langfuse, không chấm chất lượng câu chữ — chỉ cần truy xuất đúng version, đổi label và rollback.

| | Baseline | Candidate |
|---|---|---|
| Prompt name | `day13-chat` | `day13-chat` |
| Version | 1 | 2 |
| Label | `baseline` và `production` | `candidate` |
| Trace ID | `faee3743dcab4a0da42f432384426225` | `8161052ffeb75d10ff13c3de3eafbdd3` |

- Hai version: [prompt-versions.png](evidence/prompt-versions.png)
- Đổi label / rollback `production`: [prompt-rollback.png](evidence/prompt-rollback.png)
- ID ghi lại: [trace-ids.txt](evidence/trace-ids.txt)

## 5. Dashboard, SLO và alerts

`validate_dashboard.py` in `HỢP LỆ: 6/6 panel`. Time range 60 phút, refresh 30 giây.

| Panel | Ý nghĩa | Khi practice `rag_slow` |
|---|---|---|
| Latency | P50 / P95 / P99 (ms) | P95/P99 tăng lên **2651ms** (baseline ~150ms) |
| Traffic | Số request / request mỗi phút | Tăng theo load test |
| Errors | Error rate và `error_type` | **0%** — không phải `tool_fail` |
| Cost | Tổng `cost_usd` | Không tăng bất thường |
| Tokens | `tokens_in` / `tokens_out` | Không nhân 4 như `cost_spike` |
| Quality | Trung bình `quality_score` | Ổn định (~0.88) |

**SLO** ([config/slo.yaml](../config/slo.yaml), cửa sổ 28 ngày):

- P95 latency ≤ **3000ms** (99.5%) — chat còn dùng được.
- Error rate ≤ **2%** (99.0%) — bắt lỗi diện rộng, tránh nhiễu lỗi thoáng.
- Chi phí ngày ≤ **2.50 USD** — ngân sách lab, phát hiện token tăng bất thường.
- Quality trung bình ≥ **0.75** (95%) — cảnh báo retrieval hoặc câu trả lời kém.

**Ba alert** dựa trên triệu chứng/SLO, không gắn tên cờ nội bộ ([config/alert_rules.yaml](../config/alert_rules.yaml), [docs/alerts.md](../docs/alerts.md), [alerts-runbook.png](evidence/alerts-runbook.png)):

1. **Chat latency SLO breach** (warning) — P95 > 3000ms trong 10 phút.
2. **Chat request failures above SLO** (critical) — error rate > 2% trong 5 phút.
3. **Daily AI cost budget burn** (warning) — cost > 2.50 USD trong ngày UTC.

## 6. Điều tra challenge

**Challenge ID:** `day13-k4-observability-v1` (cohort K4, feature `monitoring`, ngưỡng latency 2000ms).

Lệnh: `python scripts/inject_incident.py` rồi `python scripts/load_test.py --challenge --concurrency 5`. Sau khi đủ evidence: `python scripts/inject_incident.py --disable`.

### Bước 1 — Metrics (triệu chứng)

Sau challenge (Langfuse nhóm bật), `/metrics` trên 5 request chính thức:

- P50 = **2650ms**, P95/P99 = **3766ms** (vượt 2000ms; baseline không incident ~150ms)
- Traffic = 5, **error rate = 0%**
- Cost trung bình = 0.0021 USD — không phải spike token

Cùng hướng với dashboard practice: [dashboard-rag-slow.png](evidence/dashboard-rag-slow.png) (P95 = 2651ms, error = 0). Số liệu: [hien-challenge-metric.txt](evidence/hien-challenge-metric.txt).

### Bước 2 — Traces (khoanh vùng)

Trace **đúng request challenge chậm nhất**:

| | |
|---|---|
| Trace ID | `b4f95d241e6affbacd774c4ceadaca75` |
| Session | `k4-challenge-s01` |
| Latency Langfuse | **3.766s** |
| Prompt | `day13-chat` / `production` / v2 |
| Ảnh waterfall | [hien-challenge-trace.png](evidence/hien-challenge-trace.png) (chụp từ UI) |

Span `run` ~2.65–3.8s chiếm gần hết request → chậm ở **retrieval**, không phải generation dài hay request fail. Danh sách đủ 5 session challenge: [hien-challenge-trace.txt](evidence/hien-challenge-trace.txt). Waterfall prompt của Hóa: [trace-waterfall.png](evidence/trace-waterfall.png).

Trace prompt version (Hóa): v1 `faee3743dcab4a0da42f432384426225` · v2 `8161052ffeb75d10ff13c3de3eafbdd3`.

### Bước 3 — Logs (chứng minh)

Cùng request với trace trên:

```text
correlation_id = req-1c85bbab
feature        = monitoring
session_id     = k4-challenge-s01
user_id_hash   = f00ba60b3772
latency_ms     = 3766
ts             = 2026-08-11T10:05:57.270590Z
```

Bốn request còn lại cùng feature, latency 2650ms, không có `request_failed`. Chi tiết: [hien-challenge-log.txt](evidence/hien-challenge-log.txt).

### Kết luận

| | |
|---|---|
| **Root cause** | Cờ `rag_slow`: `retrieve()` trong `app/mock_rag.py` gọi `time.sleep(2.5)`. Loại `cost_spike` vì cost không tăng; loại `tool_fail` vì không có lỗi. Ba lớp cùng một request: P95=3766ms + error 0 → trace `b4f95d241e6affbacd774c4ceadaca75` (3.766s) → log `req-1c85bbab` `latency_ms=3766`. |
| **Fix** | `python scripts/inject_incident.py --disable` → `rag_slow=false`. `/health` xác nhận incident đã tắt. |
| **Phòng ngừa** | Timeout retrieve dưới SLO 3000ms; bật alert latency P95; luôn tách span RAG và LLM; không block retrieval vô hạn; canary latency theo `feature`. |

## 7. Đóng góp cá nhân

| Thành viên | Phần việc | Commit | Điều đã học |
|---|---|---|---|
| Lê Nguyễn Minh Quang | Correlation ID, metadata, redaction PII, validator log | [2f9b59d](https://github.com/EdwardsLe202/Day13-K4-E1/commit/2f9b59d) — `feat(logging): add correlation context and PII redaction`; evidence [12eb8e8](https://github.com/EdwardsLe202/Day13-K4-E1/commit/12eb8e8) | Phải xóa contextvars giữa các request và scrub PII **trước** khi ghi JSON. Thiếu bước này thì ID rò sang request sau hoặc PII lọt file. |
| Trịnh Xuân Hóa | ≥10 traces, prompt `day13-chat` v1/v2, label và rollback | [51ef233](https://github.com/EdwardsLe202/Day13-K4-E1/commit/51ef233); evidence [3fc988b](https://github.com/EdwardsLe202/Day13-K4-E1/commit/3fc988b) | Label `production` / `candidate` cho phép rollback prompt mà không đổi code. Trace phải mang `prompt_name`, `prompt_label`, `prompt_version`. |
| Lê Duy Đông | Metric percentile, 6 panel, SLO, 3 alert và runbook | [84d7ce1](https://github.com/EdwardsLe202/Day13-K4-E1/commit/84d7ce1) — `Metrics, Traces, Dashboard & Alerts` | Alert nên bám triệu chứng (P95, error rate, cost), không bám tên implementation như `rag_slow`. |
| Trần Minh Hiển | Challenge chính thức, nối Metrics → Traces → Logs, report, test `challenge.json` / incident | [`7f71fd4`](https://github.com/EdwardsLe202/Day13-K4-E1/commit/7f71fd4); merge [`f5d1d7b`](https://github.com/EdwardsLe202/Day13-K4-E1/commit/f5d1d7b); [hien-challenge-metric.txt](evidence/hien-challenge-metric.txt), [hien-challenge-trace.txt](evidence/hien-challenge-trace.txt), [hien-challenge-log.txt](evidence/hien-challenge-log.txt), [hien-final-tests.txt](evidence/hien-final-tests.txt) | Kết luận chỉ vững khi **cùng một request** có metric, Trace ID và correlation ID. Đọc `incident` trong JSON không thay bằng chứng runtime. |
