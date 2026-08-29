import pytest

from src.infrastructure.http_client.base_client import (
    UnsafeEndpointError,
    ensure_allowed_method,
    ensure_relative_endpoint,
)


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://169.254.169.254/latest/meta-data/",
        "https://evil.example.com/steal",
        "//evil.example.com/steal",
        "\\\\evil.example.com/steal",
        "HTTP://evil.example.com",
        "file:///etc/passwd",
    ],
)
def test_absolute_endpoint_is_rejected(endpoint: str) -> None:
    with pytest.raises(UnsafeEndpointError):
        ensure_relative_endpoint(endpoint)


@pytest.mark.parametrize(
    ("endpoint", "expected"),
    [
        ("/carts/12", "/carts/12"),
        ("carts/12", "/carts/12"),
        ("  /auth/login  ", "/auth/login"),
        ("/products?limit=10", "/products?limit=10"),
    ],
)
def test_relative_endpoint_is_normalized(endpoint: str, expected: str) -> None:
    assert ensure_relative_endpoint(endpoint) == expected


def test_empty_endpoint_is_rejected() -> None:
    with pytest.raises(UnsafeEndpointError):
        ensure_relative_endpoint("   ")


def test_non_string_endpoint_is_rejected() -> None:
    with pytest.raises(UnsafeEndpointError):
        ensure_relative_endpoint({"path": "/carts"})


@pytest.mark.parametrize("method", ["get", "POST", " patch "])
def test_known_methods_are_normalized(method: str) -> None:
    assert ensure_allowed_method(method) == method.strip().upper()


@pytest.mark.parametrize("method", ["CONNECT", "TRACE", "", "DROP TABLE"])
def test_unknown_methods_are_rejected(method: str) -> None:
    with pytest.raises(UnsafeEndpointError):
        ensure_allowed_method(method)
