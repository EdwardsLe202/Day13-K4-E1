from app.logging_config import scrub_event
from app.pii import scrub_text, summarize_text


def test_scrub_email() -> None:
    out = scrub_text("Email me at student@vinuni.edu.vn")
    assert "student@" not in out
    assert "REDACTED_EMAIL" in out


def test_scrub_common_vietnamese_phone_formats() -> None:
    phone_numbers = (
        "0901234567",
        "090 123 4567",
        "090.123.4567",
        "090-123-4567",
        "+84 90 123 4567",
    )

    for phone_number in phone_numbers:
        out = scrub_text(f"Contact: {phone_number}")
        assert phone_number not in out
        assert "REDACTED_PHONE_VN" in out


def test_scrub_identity_payment_and_address_data() -> None:
    samples = {
        "001234567890": "REDACTED_CCCD",
        "4111 1111 1111 1111": "REDACTED_CREDIT_CARD",
        "B1234567": "REDACTED_PASSPORT_VN",
        "AB1234567": "REDACTED_PASSPORT_VN",
        "Địa chỉ: 12 đường Trần Duy Hưng, Hà Nội": "REDACTED_ADDRESS_VN",
    }

    for raw_value, marker in samples.items():
        out = scrub_text(f"Thông tin: {raw_value}")
        assert raw_value not in out
        assert marker in out


def test_summarize_text_redacts_before_truncating() -> None:
    raw_email = "quang@example.com"

    summary = summarize_text(f"Liên hệ {raw_email} để biết thêm thông tin", max_len=80)

    assert raw_email not in summary
    assert "REDACTED_EMAIL" in summary


def test_log_processor_scrubs_nested_context_and_payload() -> None:
    event = {
        "event": "request_received",
        "session_id": "quang@example.com",
        "payload": {
            "message_preview": "Call 090 123 4567",
            "items": ["001234567890"],
        },
    }

    scrubbed = scrub_event(None, "info", event)

    assert scrubbed["session_id"] == "[REDACTED_EMAIL]"
    assert scrubbed["payload"]["message_preview"] == "Call [REDACTED_PHONE_VN]"
    assert scrubbed["payload"]["items"] == ["[REDACTED_CCCD]"]
