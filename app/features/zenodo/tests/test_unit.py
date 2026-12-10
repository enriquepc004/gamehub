"""Unit tests for the zenodo feature — pure logic, no Flask app, no DB.

Covers how ``ZenodoService`` resolves its API URL from the environment and how
it wires the access token into the request parameters. No HTTP is performed:
these tests only exercise configuration logic.
"""

import pytest

from app.features.zenodo.configuration import get_zenodo_record_url
from app.features.zenodo.services import ZenodoService

pytestmark = pytest.mark.unit

SANDBOX_URL = "https://sandbox.zenodo.org/api/deposit/depositions"
PRODUCTION_URL = "https://zenodo.org/api/deposit/depositions"


def _service(monkeypatch, **env):
    """Build a ZenodoService with a controlled environment."""
    for key in ("FLASK_ENV", "ZENODO_API_URL", "ZENODO_ACCESS_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return ZenodoService()


def test_development_environment_uses_sandbox_url(monkeypatch):
    service = _service(monkeypatch, FLASK_ENV="development")
    assert service.ZENODO_API_URL == SANDBOX_URL
    assert get_zenodo_record_url(42, "10.5281/zenodo.42") == "https://sandbox.zenodo.org/records/42"


def test_production_environment_uses_live_url(monkeypatch):
    service = _service(monkeypatch, FLASK_ENV="production")
    assert service.ZENODO_API_URL == PRODUCTION_URL
    assert get_zenodo_record_url(42, "10.5281/zenodo.42") == "https://zenodo.org/records/42"


def test_unknown_environment_falls_back_to_sandbox_url(monkeypatch):
    service = _service(monkeypatch, FLASK_ENV="staging")
    assert service.ZENODO_API_URL == SANDBOX_URL


def test_missing_flask_env_defaults_to_sandbox_url(monkeypatch):
    service = _service(monkeypatch)
    assert service.ZENODO_API_URL == SANDBOX_URL


def test_explicit_api_url_overrides_the_environment_default(monkeypatch):
    service = _service(
        monkeypatch,
        FLASK_ENV="production",
        ZENODO_API_URL="https://example.test/api/deposit/depositions",
    )
    assert service.ZENODO_API_URL == "https://example.test/api/deposit/depositions"
    assert get_zenodo_record_url(42, "10.5281/zenodo.42") == "https://example.test/records/42"


@pytest.mark.parametrize(
    ("flask_env", "api_url", "dataset_doi", "expected_record"),
    [
        (
            "development",
            "http://fakenodo:5000/api/deposit/depositions",
            "10.0000/fakenodo.42",
            "/fakenodo/records/42?doi=10.0000%2Ffakenodo.42",
        ),
        ("production", SANDBOX_URL, "10.5281/zenodo.42", "https://sandbox.zenodo.org/records/42"),
        ("development", PRODUCTION_URL, "10.5281/zenodo.42", "https://zenodo.org/records/42"),
        (
            "development",
            "https://user:password@example.test:8443/api/deposit/depositions/?access_token=sample#fragment",
            "10.5281/zenodo.42",
            "https://example.test:8443/records/42",
        ),
    ],
    ids=["fakenodo", "sandbox-override", "production-override", "record-origin-only"],
)
def test_record_url_follows_configured_api_destination(monkeypatch, flask_env, api_url, dataset_doi, expected_record):
    service = _service(monkeypatch, FLASK_ENV=flask_env, ZENODO_API_URL=api_url)

    assert service.ZENODO_API_URL == api_url
    assert service.ZENODO_ACCESS_TOKEN is None
    assert get_zenodo_record_url(42, dataset_doi) == expected_record


@pytest.mark.parametrize("api_url", ["", "/api/deposit/depositions", "ftp://example.test", "https://[bad"])
def test_invalid_api_url_does_not_generate_a_record_link(monkeypatch, api_url):
    monkeypatch.setenv("ZENODO_API_URL", api_url)

    assert get_zenodo_record_url(42, "10.5281/zenodo.42") is None


def test_access_token_is_read_from_the_environment(monkeypatch):
    service = _service(monkeypatch, FLASK_ENV="development", ZENODO_ACCESS_TOKEN="s3cr3t")
    assert service.ZENODO_ACCESS_TOKEN == "s3cr3t"
    assert service.params == {"access_token": "s3cr3t"}
    assert service.headers == {"Content-Type": "application/json"}


def test_missing_access_token_leaves_the_param_empty(monkeypatch):
    service = _service(monkeypatch, FLASK_ENV="development")
    assert service.ZENODO_ACCESS_TOKEN is None
    assert service.params == {"access_token": None}
