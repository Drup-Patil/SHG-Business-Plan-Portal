import pytest
from cryptography.fernet import Fernet

from app.core import crypto
from app.core.config import get_settings


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setenv("FIELD_ENCRYPTION_KEY", Fernet.generate_key().decode())
    get_settings.cache_clear()
    crypto._fernet.cache_clear()
    yield
    get_settings.cache_clear()
    crypto._fernet.cache_clear()


def test_encrypt_round_trip():
    token = crypto.encrypt("9876543210")
    assert token != "9876543210"
    assert crypto.decrypt(token) == "9876543210"


def test_mobile_hash_ignores_formatting():
    assert crypto.hash_mobile("+91 98765-43210") == crypto.hash_mobile("9876543210")
    assert crypto.hash_mobile("9876543210") != crypto.hash_mobile("9876543211")


def test_mask_account():
    assert crypto.mask_account("123456789012") == "XXXXXXXX9012"
    assert crypto.mask_account("12") == "12"
