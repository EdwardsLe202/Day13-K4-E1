# Alert và Runbook

Mỗi alert dựa trên triệu chứng nhìn thấy được hoặc SLO, không gắn với tên implementation nội bộ.

## Chat latency SLO breach

- Severity: warning.
- SLI/SLO liên quan: P95 response latency, mục tiêu không quá 3.000 ms.
- Điều kiện và thời gian duy trì: P95 lớn hơn 3.000 ms trong 10 phút liên tiếp.
- Ảnh hưởng tới người dùng: câu trả lời chat chậm, dễ timeout hoặc bị gửi lại nhiều lần.
- Ba bước kiểm tra đầu tiên:
  1. Xác nhận panel Latency tăng trong cùng time range và kiểm tra Traffic để loại trừ thay đổi tải hợp lệ.
  2. Mở một trace chậm gần P95, xác định span chiếm thời gian lớn nhất.
  3. Dùng correlation ID của trace để tìm `response_sent` và các log liên quan, so sánh feature bị ảnh hưởng.
- Mitigation tạm thời: giảm concurrency, giới hạn feature bị ảnh hưởng hoặc tắt incident/configuration gây chậm sau khi được owner phê duyệt.
- Owner: AI Platform on-call.

## Chat request failures above SLO

- Severity: critical.
- SLI/SLO liên quan: request failure rate, mục tiêu không quá 2%.
- Điều kiện và thời gian duy trì: tỷ lệ `request_failed / request_received` lớn hơn 2% trong 5 phút liên tiếp.
- Ảnh hưởng tới người dùng: một phần người dùng không nhận được câu trả lời thành công.
- Ba bước kiểm tra đầu tiên:
  1. Xác nhận Error panel cho thấy error rate và `error_type` nào tăng.
  2. Mở trace của request thất bại gần thời điểm alert để xác định bước lỗi.
  3. Tra log bằng correlation ID để lấy error type và feature/session bị ảnh hưởng mà không dùng dữ liệu PII.
- Mitigation tạm thời: rollback thay đổi gần nhất hoặc tạm thời vô hiệu hóa feature gây lỗi; thông báo trạng thái nếu lỗi diện rộng.
- Owner: AI Platform on-call.

## Daily AI cost budget burn

- Severity: warning.
- SLI/SLO liên quan: cumulative response cost, ngân sách tối đa 2.50 USD mỗi ngày UTC.
- Điều kiện và thời gian duy trì: tổng `cost_usd` của `response_sent` vượt 2.50 USD trong ngày hiện tại.
- Ảnh hưởng tới người dùng: chưa nhất thiết làm gián đoạn ngay, nhưng có nguy cơ phải giới hạn dịch vụ để bảo vệ ngân sách.
- Ba bước kiểm tra đầu tiên:
  1. Xác nhận Cost panel tăng và đối chiếu Traffic cùng khoảng thời gian.
  2. Kiểm tra Tokens panel để biết tăng do input hay output tokens.
  3. Mở trace/log của request chi phí cao bằng correlation ID để xác định model và feature liên quan.
- Mitigation tạm thời: áp dụng token limit, rate limit hoặc chuyển sang cấu hình/model chi phí thấp hơn theo quy trình phê duyệt.
- Owner: AI Platform owner.
