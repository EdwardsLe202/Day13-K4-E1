from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app import logging_config
from app.main import app
from app.pii import hash_user_id


def read_events(log_path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]


def test_chat_response_log_exposes_quality_for_dashboard(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "user_id": "student-01",
                "session_id": "session-01",
                "feature": "qa",
                "message": "Explain observability",
            },
        )

    assert response.status_code == 200
    events = read_events(log_path)
    response_event = next(event for event in events if event["event"] == "response_sent")
    assert response_event["quality_score"] == response.json()["quality_score"]


def test_chat_propagates_correlation_id_and_enriches_api_logs(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)
    monkeypatch.setenv("APP_ENV", "test")

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            headers={"x-request-id": "req-A1B2C3D4"},
            json={
                "user_id": "student-01",
                "session_id": "session-01",
                "feature": "qa",
                "message": "Explain observability",
            },
        )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "req-a1b2c3d4"
    assert response.json()["correlation_id"] == "req-a1b2c3d4"
    assert response.headers["x-response-time-ms"].isdigit()

    api_events = [event for event in read_events(log_path) if event.get("service") == "api"]
    assert {event["event"] for event in api_events} == {
        "request_received",
        "response_sent",
    }
    for event in api_events:
        assert event["correlation_id"] == "req-a1b2c3d4"
        assert event["user_id_hash"] == hash_user_id("student-01")
        assert event["session_id"] == "session-01"
        assert event["feature"] == "qa"
        assert event["model"]
        assert event["env"] == "test"


def test_chat_generates_unique_ids_and_rejects_unsafe_header(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)
    payload = {
        "user_id": "student-01",
        "session_id": "session-01",
        "feature": "qa",
        "message": "Explain observability",
    }

    with TestClient(app) as client:
        first = client.post("/chat", json=payload)
        second = client.post(
            "/chat",
            headers={"x-request-id": "quang@example.com"},
            json=payload,
        )

    ids = {first.headers["x-request-id"], second.headers["x-request-id"]}
    assert len(ids) == 2
    assert all(re.fullmatch(r"req-[0-9a-f]{8}", request_id) for request_id in ids)
    assert "quang@example.com" not in log_path.read_text(encoding="utf-8")


def test_chat_redacts_pii_from_context_and_payload(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)
    raw_email = "quang@example.com"
    raw_phone = "090 123 4567"
    raw_card = "4111 1111 1111 1111"

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "user_id": raw_email,
                "session_id": raw_email,
                "feature": "qa",
                "message": f"Email {raw_email}; call {raw_phone}; card {raw_card}",
            },
        )

    rendered_logs = log_path.read_text(encoding="utf-8")
    assert response.status_code == 200
    assert raw_email not in rendered_logs
    assert raw_phone not in rendered_logs
    assert raw_card not in rendered_logs
    assert "REDACTED_EMAIL" in rendered_logs
    assert "REDACTED_PHONE_VN" in rendered_logs
    assert "REDACTED_CREDIT_CARD" in rendered_logs
