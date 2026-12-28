import socket

import pytest

from backend.app.security.url_safety import UnsafeUrlError, validate_public_url


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "http://127.0.0.1:8000/",
        "http://10.0.0.5/",
        "http://169.254.169.254/latest/meta-data/",
        "file:///etc/passwd",
        "http://user:password@example.com/",
    ],
)
def test_validate_public_url_blocks_unsafe_targets(url):
    with pytest.raises(UnsafeUrlError):
        validate_public_url(url, resolve=False)


def test_validate_public_url_rejects_private_dns_results(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.10", 80))
        ],
    )

    with pytest.raises(UnsafeUrlError, match="private or unsafe"):
        validate_public_url("https://example.test", resolve=True)


def test_validate_public_url_accepts_public_ip():
    assert (
        validate_public_url("https://8.8.8.8/path", resolve=False)
        == "https://8.8.8.8/path"
    )


def test_validate_public_url_rejects_invalid_port():
    with pytest.raises(UnsafeUrlError, match="invalid port"):
        validate_public_url("https://example.com:99999/", resolve=False)
