import re
from hashlib import sha256
from itertools import count
from threading import Thread

import pytest
import requests
from werkzeug.serving import make_server

from fakenodo import app as fakenodo

pytestmark = pytest.mark.integration
REQUEST_TIMEOUT = 5
ORIGINAL_CSV = b"id,rating\n1,5\n"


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


def create_draft(fakenodo_api_url):
    response = requests.post(fakenodo_api_url, json={"metadata": {"title": "Steam dataset"}}, timeout=REQUEST_TIMEOUT)
    assert response.status_code == 201
    draft = response.json()
    return f"{fakenodo_api_url}/{draft['id']}", draft


def upload_csv(detail_url, filename, content):
    return requests.post(
        f"{detail_url}/files",
        data={"name": filename},
        files={"file": (filename, content, "text/csv")},
        timeout=REQUEST_TIMEOUT,
    )


def test_publish_multiple_csvs_over_http(fakenodo_api_url):
    detail_url, draft = create_draft(fakenodo_api_url)
    other_url, other_draft = create_draft(fakenodo_api_url)
    expected_files = []
    for filename, content in (
        ("games.csv", b"id,title\n1,Example game\n"),
        ("reviews.csv", b"id,rating\n1,5\n"),
    ):
        expected = {"filename": filename, "filesize": len(content), "checksum": f"sha256:{sha256(content).hexdigest()}"}
        upload = upload_csv(detail_url, filename, content)
        assert upload.status_code == 201
        assert upload.json() == expected
        expected_files.append(expected)

    publish = requests.post(f"{detail_url}/actions/publish", timeout=REQUEST_TIMEOUT)
    assert publish.status_code == 202
    published = publish.json()
    doi = published["doi"]
    assert re.fullmatch(r"10\.0000/fakenodo\.[0-9a-f]{32}", doi)
    assert published == {**draft, "files": expected_files, "submitted": True, "doi": doi}

    detail = requests.get(detail_url, timeout=REQUEST_TIMEOUT)
    assert detail.status_code == 200
    assert detail.json() == published
    assert requests.get(other_url, timeout=REQUEST_TIMEOUT).json() == other_draft


@pytest.mark.parametrize(
    "fields",
    [{"file": ("games.csv", b"id,title\n")}, {"name": (None, "games.csv")}],
    ids=["missing-name", "missing-file"],
)
def test_invalid_multipart_upload_keeps_draft_unchanged(fakenodo_api_url, fields):
    detail_url, draft = create_draft(fakenodo_api_url)

    response = requests.post(f"{detail_url}/files", files=fields, timeout=REQUEST_TIMEOUT)

    assert response.status_code == 400
    assert response.json()["message"]
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).json() == draft


def test_cannot_publish_empty_draft_over_http(fakenodo_api_url):
    detail_url, draft = create_draft(fakenodo_api_url)

    response = requests.post(f"{detail_url}/actions/publish", timeout=REQUEST_TIMEOUT)

    assert response.status_code == 400
    assert response.json()["message"]
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).json() == draft


def test_missing_draft_rejects_upload_and_publication(fakenodo_api_url):
    detail_url = f"{fakenodo_api_url}/1"

    upload = upload_csv(detail_url, "games.csv", b"id,title\n")
    publish = requests.post(f"{detail_url}/actions/publish", timeout=REQUEST_TIMEOUT)

    assert upload.status_code == publish.status_code == 404
    assert upload.json()["message"]
    assert publish.json()["message"]
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == []


def test_publication_rejects_more_files_and_republishing(fakenodo_api_url):
    detail_url, _ = create_draft(fakenodo_api_url)
    assert upload_csv(detail_url, "games.csv", b"id,title\n").status_code == 201
    publish_url = f"{detail_url}/actions/publish"
    first_publish = requests.post(publish_url, timeout=REQUEST_TIMEOUT)
    assert first_publish.status_code == 202

    upload = upload_csv(detail_url, "reviews.csv", b"id,rating\n")
    republish = requests.post(publish_url, timeout=REQUEST_TIMEOUT)

    assert upload.status_code == 403
    assert republish.status_code == 409
    assert requests.get(detail_url, timeout=REQUEST_TIMEOUT).json() == first_publish.json()


def publish_original_csv(fakenodo_api_url):
    detail_url, _ = create_draft(fakenodo_api_url)
    assert upload_csv(detail_url, "games.csv", ORIGINAL_CSV).status_code == 201
    response = requests.post(f"{detail_url}/actions/publish", timeout=REQUEST_TIMEOUT)
    assert response.status_code == 202
    return detail_url, response.json()


def new_version_url(fakenodo_api_url, original_url):
    response = requests.post(f"{original_url}/actions/newversion", timeout=REQUEST_TIMEOUT)
    assert response.status_code == 201
    url = response.json()["links"]["latest_draft"]
    assert url.startswith(f"{fakenodo_api_url}/")
    assert url != original_url
    return url


def test_editing_published_metadata_keeps_the_same_doi(fakenodo_api_url):
    original_url, original = publish_original_csv(fakenodo_api_url)
    metadata = {**original["metadata"], "title": "Corrected title"}

    update = requests.put(original_url, json={"metadata": metadata}, timeout=REQUEST_TIMEOUT)

    assert update.status_code == 200
    expected = {**original, "metadata": metadata}
    assert update.json() == expected
    listing = requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT)
    assert listing.status_code == 200
    assert listing.json() == [expected]


@pytest.mark.parametrize(
    ("filename", "content", "replaces_original"),
    [("games.csv", b"id,rating\n1,4\n", True), ("reviews.csv", ORIGINAL_CSV, False)],
    ids=["modify-same-size", "add-identical-content"],
)
def test_changed_files_get_a_new_doi_with_the_same_concept(fakenodo_api_url, filename, content, replaces_original):
    original_url, original = publish_original_csv(fakenodo_api_url)
    version_url = new_version_url(fakenodo_api_url, original_url)
    response = requests.get(version_url, timeout=REQUEST_TIMEOUT)
    assert response.status_code == 200
    draft = response.json()
    assert draft["id"] != original["id"]
    assert draft["previous_version_id"] == original["id"]
    assert draft["files"] == original["files"]
    assert draft["metadata"] == original["metadata"]
    assert draft["submitted"] is False
    assert "doi" not in draft

    upload = upload_csv(version_url, filename, content)
    assert upload.status_code == 201
    expected_files = [upload.json()] if replaces_original else [*original["files"], upload.json()]
    response = requests.post(f"{version_url}/actions/publish", timeout=REQUEST_TIMEOUT)

    assert response.status_code == 202
    published = response.json()
    assert re.fullmatch(r"10\.0000/fakenodo\.[0-9a-f]{32}", published["doi"])
    assert published["doi"] != original["doi"]
    assert published["conceptdoi"] == original["conceptdoi"]
    assert published["conceptrecid"] == original["conceptrecid"]
    assert published == {**draft, "files": expected_files, "submitted": True, "doi": published["doi"]}
    assert requests.get(original_url, timeout=REQUEST_TIMEOUT).json() == original
    assert requests.get(version_url, timeout=REQUEST_TIMEOUT).json() == published
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == [original, published]


@pytest.mark.parametrize("reupload", [False, True], ids=["metadata-only", "identical-file"])
def test_version_with_unchanged_files_stays_in_draft(fakenodo_api_url, reupload):
    original_url, original = publish_original_csv(fakenodo_api_url)
    version_url = new_version_url(fakenodo_api_url, original_url)
    update = requests.put(version_url, json={"metadata": {"title": "Corrected title"}}, timeout=REQUEST_TIMEOUT)
    assert update.status_code == 200
    draft = update.json()
    if reupload:
        upload = upload_csv(version_url, "games.csv", ORIGINAL_CSV)
        assert upload.status_code == 201
        assert upload.json() == original["files"][0]

    response = requests.post(f"{version_url}/actions/publish", timeout=REQUEST_TIMEOUT)

    assert response.status_code == 409
    assert response.json()["message"]
    assert draft["submitted"] is False
    assert "doi" not in draft
    assert requests.get(version_url, timeout=REQUEST_TIMEOUT).json() == draft
    assert requests.get(original_url, timeout=REQUEST_TIMEOUT).json() == original


@pytest.mark.parametrize(("draft_exists", "status"), [(True, 400), (False, 404)], ids=["unpublished", "missing"])
def test_new_version_requires_a_published_deposition(fakenodo_api_url, draft_exists, status):
    detail_url, draft = create_draft(fakenodo_api_url)
    target_url = detail_url if draft_exists else f"{fakenodo_api_url}/{draft['id'] + 1}"

    response = requests.post(f"{target_url}/actions/newversion", timeout=REQUEST_TIMEOUT)

    assert response.status_code == status
    assert response.json()["message"]
    assert requests.get(fakenodo_api_url, timeout=REQUEST_TIMEOUT).json() == [draft]
