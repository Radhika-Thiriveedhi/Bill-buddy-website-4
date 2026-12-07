import io
import pytest
from werkzeug.datastructures import FileStorage
from app import create_app
from config import Config, TestConfig
from app.utils.validators import allowed_file, save_uploaded_file, safe_int


def test_security_response_headers_and_404(client):
    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.headers.get("X-Content-Type-Options") == "nosniff"
    assert res_health.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert res_health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    res_404 = client.get("/missing-billbuddy-route-xyz")
    assert res_404.status_code == 404


def test_cookie_hardening_and_upload_validation(tmp_path):
    assert Config.SESSION_COOKIE_HTTPONLY is True
    assert Config.SESSION_COOKIE_SAMESITE == "Lax"
    assert TestConfig.TESTING is True

    assert allowed_file("receipt.pdf", Config.ALLOWED_RECEIPT_EXTENSIONS) is True
    assert allowed_file("malware.exe", Config.ALLOWED_RECEIPT_EXTENSIONS) is False

    good = FileStorage(stream=io.BytesIO(b"%PDF-1.4"), filename="dinner receipt.pdf")
    saved = save_uploaded_file(good, str(tmp_path), Config.ALLOWED_RECEIPT_EXTENSIONS, prefix="rcpt_")
    assert saved is not None and saved.startswith("rcpt_") and saved.endswith(".pdf")

    bad = FileStorage(stream=io.BytesIO(b"<html></html>"), filename="payload.html")
    with pytest.raises(ValueError, match="Unsupported file type"):
        save_uploaded_file(bad, str(tmp_path), Config.ALLOWED_RECEIPT_EXTENSIONS)


def test_safe_int_helper_boundaries():
    assert safe_int("42") == 42
    assert safe_int(None, 7) == 7
    assert safe_int("not-an-int", -1) == -1
