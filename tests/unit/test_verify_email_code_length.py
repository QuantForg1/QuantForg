import pytest
from pydantic import ValidationError

from app.presentation.schemas.auth import VerifyEmailRequest


@pytest.mark.parametrize("code", ["123456", "40923620", "1234567890"])
def test_accepts_6_to_10_digit_codes(code):
    assert VerifyEmailRequest(email="a@example.com", token=code).token == code


@pytest.mark.parametrize("code", ["12345", "12345678901", "12ab56"])
def test_rejects_bad_codes(code):
    with pytest.raises(ValidationError):
        VerifyEmailRequest(email="a@example.com", token=code)
