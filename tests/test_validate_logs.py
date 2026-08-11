from __future__ import annotations

import json
from pathlib import Path

from scripts import validate_logs


def test_validator_detects_raw_vietnamese_phone(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    log_path = tmp_path / "logs.jsonl"
    record = {
        "ts": "2026-08-10T00:00:00Z",
        "level": "info",
        "service": "api",
        "event": "request_received",
        "correlation_id": "req-12345678",
        "user_id_hash": "abc123",
        "session_id": "session-01",
        "feature": "monitoring",
        "model": "fake-llm",
        "env": "test",
        "payload": {"message_preview": "Contact 090 123 4567"},
    }
    log_path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    monkeypatch.setattr(validate_logs, "LOG_PATH", log_path)

    validate_logs.main()

    output = capsys.readouterr().out
    assert "Potential PII leaks detected: 1" in output
    assert "phone_vn" in output
    assert "[FAILED] PII scrubbing" in output


def test_validator_accepts_clean_enriched_api_logs(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    log_path = tmp_path / "logs.jsonl"
    records = [
        {
            "ts": "2026-08-10T00:00:00Z",
            "level": "info",
            "service": "api",
            "event": "request_received",
            "correlation_id": correlation_id,
            "user_id_hash": "abc123",
            "session_id": f"session-{index}",
            "feature": "monitoring",
            "model": "fake-llm",
            "env": "test",
            "payload": {"message_preview": "Explain observability"},
        }
        for index, correlation_id in enumerate(
            ("req-1234abcd", "req-5678efab"), start=1
        )
    ]
    log_path.write_text(
        "\n".join(json.dumps(record, ensure_ascii=False) for record in records) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(validate_logs, "LOG_PATH", log_path)

    validate_logs.main()

    output = capsys.readouterr().out
    assert "Records with missing required fields: 0" in output
    assert "Records with missing enrichment (context): 0" in output
    assert "Unique correlation IDs found: 2" in output
    assert "Potential PII leaks detected: 0" in output
    assert "Estimated Score: 100/100" in output


def test_validator_rejects_invalid_correlation_id(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    log_path = tmp_path / "logs.jsonl"
    record = {
        "ts": "2026-08-10T00:00:00Z",
        "level": "info",
        "service": "api",
        "event": "request_received",
        "correlation_id": "unsafe-request-id",
        "user_id_hash": "abc123",
        "session_id": "session-01",
        "feature": "monitoring",
        "model": "fake-llm",
        "env": "test",
        "payload": {"message_preview": "Explain observability"},
    }
    log_path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    monkeypatch.setattr(validate_logs, "LOG_PATH", log_path)

    validate_logs.main()

    output = capsys.readouterr().out
    assert "Records with missing required fields: 1" in output
    assert "Unique correlation IDs found: 0" in output
    assert "[FAILED] Missing required fields" in output
