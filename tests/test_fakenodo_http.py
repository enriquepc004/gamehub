import pytest

from fakenodo.app import app

pytestmark = pytest.mark.unit


def test_health_returns_ok():
    response = app.test_client().get("/health")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/deposit/depositions"),
        ("POST", "/api/deposit/depositions"),
        ("GET", "/api/deposit/depositions/1"),
        ("DELETE", "/api/deposit/depositions/1"),
    ],
)
def test_deposition_management_routes_are_registered(method, path):
    endpoint, _ = app.url_map.bind("localhost").match(path, method=method)

    assert endpoint.startswith("depositions.")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/deposit/depositions/1/files"),
        ("POST", "/api/deposit/depositions/1/actions/publish"),
    ],
)
def test_pending_deposition_operation_returns_json(method, path):
    response = app.test_client().open(path, method=method)

    assert response.status_code == 501
    assert response.is_json
    assert response.get_json()["message"]


@pytest.mark.parametrize(
    ("identifier", "status"),
    [("-1", 404), ("1.5", 404), ("abc", 404)],
)
def test_deposition_route_matches_unsigned_integer_ids(identifier, status):
    response = app.test_client().get(f"/api/deposit/depositions/{identifier}")

    assert response.status_code == status


def test_zero_matches_the_deposition_id_route():
    _, arguments = app.url_map.bind("localhost").match("/api/deposit/depositions/0", method="GET")

    assert arguments == {"deposition_id": 0}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/health"),
        ("DELETE", "/api/deposit/depositions"),
        ("POST", "/api/deposit/depositions/1"),
        ("GET", "/api/deposit/depositions/1/files"),
        ("GET", "/api/deposit/depositions/1/actions/publish"),
    ],
)
def test_routes_reject_unsupported_methods(method, path):
    response = app.test_client().open(path, method=method)

    assert response.status_code == 405
