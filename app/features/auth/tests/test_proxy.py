import pytest
from flask import Flask, request

from app.features.auth.config import inject_config

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("trusted_hops, expected_ip", [(None, "192.0.2.1"), ("1", "192.0.2.2")])
def test_forwarded_ip_depends_on_trusted_proxies(monkeypatch, trusted_hops, expected_ip):
    if trusted_hops is None:
        monkeypatch.delenv("AUTH_TRUSTED_PROXY_HOPS", raising=False)
    else:
        monkeypatch.setenv("AUTH_TRUSTED_PROXY_HOPS", trusted_hops)

    app = Flask(__name__)
    inject_config(app)
    app.add_url_rule("/", view_func=lambda: request.remote_addr)

    response = app.test_client().get(
        "/",
        headers={"X-Forwarded-For": "203.0.113.8, 192.0.2.2"},
        environ_overrides={"REMOTE_ADDR": "192.0.2.1"},
    )
    assert response.text == expected_ip
