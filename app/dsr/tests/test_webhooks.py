"""Webhooks reach n8n in the contract's format (section 4.4)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from dsr import webhooks


class _Recorder(BaseHTTPRequestHandler):
    calls: list[dict] = []
    status = 200

    def do_POST(self) -> None:  # noqa: N802
        body = self.rfile.read(int(self.headers["Content-Length"]))
        _Recorder.calls.append(
            {"path": self.path, "token": self.headers["X-NEMI-Token"], "body": json.loads(body)}
        )
        self.send_response(_Recorder.status)
        self.end_headers()

    def log_message(self, *args) -> None:
        pass


@pytest.fixture
def n8n(settings):
    _Recorder.calls = []
    _Recorder.status = 200
    server = HTTPServer(("127.0.0.1", 0), _Recorder)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    settings.N8N_WEBHOOK_BASE_URL = f"http://127.0.0.1:{server.server_port}/"
    settings.DJANGO_TO_N8N_TOKEN = "n8n-token"
    yield _Recorder
    server.shutdown()


def test_execute_deletion_payload_and_token(n8n) -> None:
    webhooks.execute_deletion(42, 2)

    assert n8n.calls == [
        {
            "path": "/webhook/execute-deletion",
            "token": "n8n-token",
            "body": {"request_id": 42, "attempt": 2},
        }
    ]


def test_send_refusal_payload(n8n) -> None:
    webhooks.send_refusal(42, "Legal obligation to keep invoices.")

    assert n8n.calls[0]["path"] == "/webhook/send-refusal"
    assert n8n.calls[0]["body"] == {
        "request_id": 42,
        "reason": "Legal obligation to keep invoices.",
    }


def test_error_answer_raises(n8n) -> None:
    n8n.status = 500

    with pytest.raises(webhooks.WebhookError):
        webhooks.execute_deletion(42, 1)


def test_unreachable_n8n_raises(settings) -> None:
    settings.N8N_WEBHOOK_BASE_URL = "http://127.0.0.1:9"

    with pytest.raises(webhooks.WebhookError):
        webhooks.execute_deletion(42, 1)


def test_no_base_url_sends_nothing(settings, caplog) -> None:
    settings.N8N_WEBHOOK_BASE_URL = ""

    webhooks.execute_deletion(42, 1)

    assert "not set" in caplog.text


def test_only_http_urls_are_called(settings) -> None:
    settings.N8N_WEBHOOK_BASE_URL = "file:///etc"

    with pytest.raises(webhooks.WebhookError):
        webhooks.execute_deletion(42, 1)


def test_bodies_carry_who_the_request_is_about(n8n) -> None:
    who = {
        "sender_email": "jane@example.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "thread_id": "thread-001",
    }
    webhooks.execute_deletion(42, 1, who=who)
    webhooks.send_refusal(42, "Legal obligation.", who=who)

    assert n8n.calls[0]["body"] == {"request_id": 42, "attempt": 1, **who}
    assert n8n.calls[1]["body"] == {"request_id": 42, "reason": "Legal obligation.", **who}
