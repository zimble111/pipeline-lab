import importlib.util
import time
from pathlib import Path
from urllib.error import HTTPError

import pytest

probe = Path(__file__).resolve().parents[1] / "scripts" / "check_http.py"
spec = importlib.util.spec_from_file_location("check_http", probe)
check_http = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_http)


def test_health_retries_connection_reset(monkeypatch):
    outcomes = iter((ConnectionResetError(104, "Connection reset by peer"), {"status": "ok"}))

    def get_json(_url, **_kwargs):
        result = next(outcomes)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(check_http, "get_json", get_json)
    assert check_http.wait_until_ready("http://127.0.0.1:8080", time.monotonic() + 1) == {
        "status": "ok"
    }


def test_health_does_not_retry_http_500(monkeypatch):
    def get_json(url, **_kwargs):
        raise HTTPError(url, 500, "Internal Server Error", {}, None)

    def unexpected_retry(_seconds):
        pytest.fail("HTTP 500 should stop the smoke test immediately")

    monkeypatch.setattr(check_http, "get_json", get_json)
    monkeypatch.setattr(check_http.time, "sleep", unexpected_retry)
    with pytest.raises(RuntimeError, match=r"HTTP 500"):
        check_http.wait_until_ready("http://127.0.0.1:8080", time.monotonic() + 1)


def test_health_stops_retry_at_deadline(monkeypatch):
    def get_json(_url, **_kwargs):
        raise ConnectionResetError(104, "Connection reset by peer")

    monkeypatch.setattr(check_http, "get_json", get_json)
    with pytest.raises(RuntimeError, match=r"/health не отвечает"):
        check_http.wait_until_ready("http://127.0.0.1:8080", time.monotonic())
