from itertools import count
from threading import Thread

import pytest
import requests
from werkzeug.serving import make_server

from fakenodo import app as fakenodo

pytestmark = pytest.mark.integration
REQUEST_TIMEOUT = 5


@pytest.fixture
def fakenodo_api_url(monkeypatch):
    """Run an isolated fakenodo instance over HTTP on a free loopback port."""
    monkeypatch.setattr(fakenodo, "records", {})
    monkeypatch.setattr(fakenodo, "deposition_ids", count(1))

    server = make_server("127.0.0.1", 0, fakenodo.app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/api/deposit/depositions"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_draft_lifecycle_over_http(fakenodo_api_url):
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == []

    metadata = {"title": "Original dataset", "description": "Original description"}
    creation = requests.post(fakenodo_api_url, json={"metadata": metadata}, timeout=REQUEST_TIMEOUT)
    assert creation.status_code == 201
    draft = creation.json()
    assert draft["metadata"] == metadata
    assert draft["submitted"] is False
    detail_url = f"{fakenodo_api_url}/{draft['id']}"

    listing = requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT)
    assert listing.status_code == 200
    assert listing.json() == [draft]

    detail = requests.get(detail_url, timeout=REQUEST_TIMEOUT)
    assert detail.status_code == 200
    assert detail.json() == draft

    updated_metadata = {"title": "Updated dataset"}
    update = requests.put(detail_url, json={"metadata": updated_metadata}, timeout=REQUEST_TIMEOUT)
    assert update.status_code == 200
    assert update.json() == {**draft, "metadata": updated_metadata}
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).json() == update.json()

    deletion = requests.delete(detail_url, timeout=REQUEST_TIMEOUT)
    assert deletion.status_code == 204
    assert deletion.content == b""
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).status_code == 404
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == []


def test_invalid_metadata_create_and_update_over_http(fakenodo_api_url):
    invalid_metadata = {"metadata": []}
    invalid_create = requests.post(fakenodo_api_url, json=invalid_metadata, timeout=REQUEST_TIMEOUT)
    assert invalid_create.status_code == 400
    assert invalid_create.json()["message"]
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == []

    creation = requests.post(fakenodo_api_url, json={"metadata": {"title": "Keep me"}}, timeout=REQUEST_TIMEOUT)
    assert creation.status_code == 201
    draft = creation.json()
    detail_url = f"{fakenodo_api_url}/{draft['id']}"

    invalid_update = requests.put(detail_url, json=invalid_metadata, timeout=REQUEST_TIMEOUT)
    assert invalid_update.status_code == 400
    assert invalid_update.json()["message"]
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).json() == draft


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_missing_draft_over_http(fakenodo_api_url, method):
    payload = {"metadata": {}} if method == "PUT" else None
    response = requests.request(method, f"{fakenodo_api_url}/1", json=payload, timeout=REQUEST_TIMEOUT)

    assert response.status_code == 404
    assert response.json()["message"]
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == []
