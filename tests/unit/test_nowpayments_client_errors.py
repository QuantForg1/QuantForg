import pytest

from app.domain.billing import nowpayments
from app.domain.billing.nowpayments import NowPaymentsLiveClient


class _Resp:
    def __init__(self, raw: bytes) -> None:
        self._raw = raw

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _client() -> NowPaymentsLiveClient:
    return NowPaymentsLiveClient(api_key="k", base_url="https://api.nowpayments.io/v1")


def test_timeout_becomes_handled_runtime_error(monkeypatch):
    def boom(*a, **k):
        raise TimeoutError("read timed out")

    monkeypatch.setattr(nowpayments, "urlopen", boom)
    with pytest.raises(RuntimeError, match="network error"):
        _client().create_invoice({"price_amount": 1})


def test_non_json_response_becomes_handled_runtime_error(monkeypatch):
    monkeypatch.setattr(
        nowpayments, "urlopen", lambda *_a, **_k: _Resp(b"<html>oops</html>")
    )
    with pytest.raises(RuntimeError, match="invalid response"):
        _client().create_invoice({"price_amount": 1})
