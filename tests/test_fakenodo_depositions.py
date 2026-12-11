import re
from hashlib import sha256
from io import BytesIO
from itertools import count

import pytest

from fakenodo import app as fakenodo

pytestmark = pytest.mark.unit
DEPOSITIONS = "/api/deposit/depositions"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(fakenodo, "records", {})
    monkeypatch.setattr(fakenodo, "deposition_ids", count(1))
    return fakenodo.app.test_client()


def test_list_starts_empty(client):
    response = client.get(DEPOSITIONS)

    assert response.status_code == 200
    assert response.get_json() == []


@pytest.mark.parametrize("payload", [{}, {"metadata": {}}])
def test_create_empty_draft(client, payload):
    response = client.post(DEPOSITIONS, json=payload)

    assert response.status_code == 201
    draft = response.get_json()
    assert isinstance(draft["id"], int) and draft["id"] > 0
    assert draft["metadata"] == {}
    assert draft["submitted"] is False
    assert client.get(DEPOSITIONS).get_json() == [draft]


def test_list_preserves_each_depositions_metadata(client):
    expected = {}
    for title in ("Steam games", "Steam reviews"):
        metadata = {"title": title, "upload_type": "dataset", "creators": [{"name": "Jane Doe"}]}
        response = client.post(DEPOSITIONS, json={"metadata": metadata})
        assert response.status_code == 201
        draft = response.get_json()
        assert draft["metadata"] == metadata
        assert draft["submitted"] is False
        assert draft["id"] not in expected
        expected[draft["id"]] = draft

    listing = client.get(DEPOSITIONS)
    assert listing.status_code == 200
    drafts = listing.get_json()
    assert len(drafts) == 2
    assert {draft["id"]: draft for draft in drafts} == expected


@pytest.mark.parametrize(
    "body",
    [b"", b"{", b"null", b"[]", b'{"metadata": null}', b'{"metadata": []}', b'{"metadata": "title"}'],
    ids=["empty-body", "malformed-json", "null", "array", "null-metadata", "array-metadata", "string-metadata"],
)
def test_invalid_create_keeps_existing_draft(client, body):
    existing = client.post(DEPOSITIONS, json={"metadata": {"title": "Original"}}).get_json()

    response = client.post(DEPOSITIONS, data=body, content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [existing]


def test_retrieve_requested_draft(client):
    client.post(DEPOSITIONS, json={"metadata": {"title": "First"}})
    draft = client.post(DEPOSITIONS, json={"metadata": {"title": "Second"}}).get_json()

    response = client.get(f"{DEPOSITIONS}/{draft['id']}")

    assert response.status_code == 200
    assert response.get_json() == draft


@pytest.mark.parametrize("method", ["GET", "DELETE"])
@pytest.mark.parametrize("missing_id", [0, 2])
def test_missing_deposition_returns_json_and_preserves_existing_draft(client, method, missing_id):
    existing = client.post(DEPOSITIONS, json={}).get_json()

    response = client.open(f"{DEPOSITIONS}/{missing_id}", method=method)

    assert response.status_code == 404
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [existing]


def test_delete_removes_only_the_requested_draft(client):
    survivor = client.post(DEPOSITIONS, json={"metadata": {"title": "Keep"}}).get_json()
    removed = client.post(DEPOSITIONS, json={"metadata": {"title": "Delete"}}).get_json()
    url = f"{DEPOSITIONS}/{removed['id']}"

    response = client.delete(url)

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.get(DEPOSITIONS).get_json() == [survivor]
    new_draft = client.post(DEPOSITIONS, json={}).get_json()
    assert new_draft["id"] not in (survivor["id"], removed["id"])


@pytest.mark.parametrize("metadata", [{"title": "Updated"}, {}], ids=["replace", "clear"])
def test_update_replaces_only_the_requested_drafts_metadata(client, metadata):
    original = {"title": "Original", "description": "Old description"}
    draft = client.post(DEPOSITIONS, json={"metadata": original}).get_json()
    other = client.post(DEPOSITIONS, json={"metadata": {"title": "Other"}}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"

    response = client.put(url, json={"metadata": metadata})

    expected = {**draft, "metadata": metadata}
    assert response.status_code == 200
    assert response.get_json() == expected
    assert client.get(url).get_json() == expected
    assert {item["id"]: item for item in client.get(DEPOSITIONS).get_json()} == {
        draft["id"]: expected,
        other["id"]: other,
    }


def test_update_preserves_publication_status_and_doi(client):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    deposition_id = draft["id"]
    published = {**draft, "submitted": True, "doi": "10.0000/fake.1"}
    fakenodo.records[deposition_id] = published.copy()
    url = f"{DEPOSITIONS}/{deposition_id}"
    metadata = {"title": "Updated"}

    response = client.put(url, json={"metadata": metadata, "submitted": False, "doi": "ignored"})

    assert response.status_code == 200
    assert response.get_json() == {**published, "metadata": metadata}
    assert client.get(url).get_json() == response.get_json()


@pytest.mark.parametrize("body", [b"", b"{", b"null", b"[]", b"{}", b'{"metadata": null}', b'{"metadata": []}'])
def test_invalid_update_preserves_existing_metadata(client, body):
    draft = client.post(DEPOSITIONS, json={"metadata": {"title": "Original"}}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"

    response = client.put(url, data=body, content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["message"]
    assert client.get(url).get_json() == draft


@pytest.mark.parametrize("missing_id", [0, 2])
def test_update_missing_deposition_returns_json_and_creates_nothing(client, missing_id):
    draft = client.post(DEPOSITIONS, json={}).get_json()

    response = client.put(f"{DEPOSITIONS}/{missing_id}", json={"metadata": {"title": "Updated"}})

    assert response.status_code == 404
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [draft]


@pytest.mark.parametrize("size", [0, 65536, 65537], ids=["empty", "one-chunk", "two-chunks"])
def test_upload_reports_size_and_checksum(client, size):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"
    content = b"x" * size

    response = client.post(f"{url}/files", data={"name": "games.csv", "file": (BytesIO(content), "games.csv")})

    assert response.status_code == 201
    expected = {"filename": "games.csv", "filesize": size, "checksum": f"sha256:{sha256(content).hexdigest()}"}
    assert response.get_json() == expected
    assert client.get(url).get_json() == {**draft, "files": [expected]}


def test_multiple_uploads_are_associated_with_the_target_draft(client):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    other = client.post(DEPOSITIONS, json={}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"
    uploaded = []
    for filename in ("games.csv", "reviews.csv"):
        response = client.post(f"{url}/files", data={"name": filename, "file": (BytesIO(b"data"), filename)})
        assert response.status_code == 201
        assert response.get_json()["filename"] == filename
        uploaded.append(response.get_json())

    assert client.get(url).get_json()["files"] == uploaded
    assert client.get(f"{DEPOSITIONS}/{other['id']}").get_json() == other


@pytest.mark.parametrize(
    ("name", "filename"),
    [(None, "games.csv"), ("   ", "games.csv"), ("games.csv", None), ("games.csv", "")],
    ids=["missing-name", "blank-name", "missing-file", "empty-filename"],
)
def test_invalid_upload_keeps_the_draft_unchanged(client, name, filename):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"
    data = {}
    if name is not None:
        data["name"] = name
    if filename is not None:
        data["file"] = (BytesIO(b"data"), filename)

    response = client.post(f"{url}/files", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["message"]
    assert client.get(url).get_json() == draft


@pytest.mark.parametrize("missing_id", [0, 2])
def test_upload_to_missing_deposition_returns_json_and_creates_nothing(client, missing_id):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    data = {"name": "games.csv", "file": (BytesIO(b"data"), "games.csv")}

    response = client.post(f"{DEPOSITIONS}/{missing_id}/files", data=data)

    assert response.status_code == 404
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [draft]


def test_upload_to_published_deposition_is_rejected(client):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    published = {**draft, "submitted": True}
    fakenodo.records[draft["id"]] = published.copy()
    url = f"{DEPOSITIONS}/{draft['id']}"
    data = {"name": "games.csv", "file": (BytesIO(b"data"), "games.csv")}

    response = client.post(f"{url}/files", data=data)

    assert response.status_code == 403
    assert response.get_json()["message"]
    assert client.get(url).get_json() == published


def create_draft_with_files(client, *filenames):
    response = client.post(DEPOSITIONS, json={"metadata": {"title": "Steam games"}})
    assert response.status_code == 201
    url = f"{DEPOSITIONS}/{response.get_json()['id']}"
    for filename in filenames:
        upload = client.post(f"{url}/files", data={"name": filename, "file": (BytesIO(b"data"), filename)})
        assert upload.status_code == 201
    return url


def test_publish_preserves_files_and_exposes_a_doi(client):
    url = create_draft_with_files(client, "games.csv", "reviews.csv")
    draft = client.get(url).get_json()

    response = client.post(f"{url}/actions/publish")

    assert response.status_code == 202
    published = response.get_json()
    doi = published["doi"]
    assert re.fullmatch(r"10\.0000/fakenodo\.[0-9a-f]{32}", doi)
    assert published == {**draft, "submitted": True, "doi": doi}
    assert client.get(url).get_json() == published
    assert client.get(DEPOSITIONS).get_json() == [published]


def test_distinct_depositions_receive_distinct_dois(client):
    first_url = create_draft_with_files(client, "games.csv")
    second_url = create_draft_with_files(client, "games.csv")

    first = client.post(f"{first_url}/actions/publish")
    second = client.post(f"{second_url}/actions/publish")

    assert first.status_code == second.status_code == 202
    assert first.get_json()["doi"] != second.get_json()["doi"]


def test_editing_published_metadata_preserves_doi_and_files(client):
    url = create_draft_with_files(client, "games.csv")
    publication = client.post(f"{url}/actions/publish")
    assert publication.status_code == 202
    metadata = {"title": "Updated"}

    response = client.put(url, json={"metadata": metadata})

    assert response.status_code == 200
    expected = {**publication.get_json(), "metadata": metadata}
    assert response.get_json() == expected
    assert client.get(url).get_json() == expected


def test_publish_without_files_keeps_deposition_in_draft(client):
    draft = client.post(DEPOSITIONS, json={}).get_json()
    url = f"{DEPOSITIONS}/{draft['id']}"

    response = client.post(f"{url}/actions/publish")

    assert response.status_code == 400
    assert response.get_json()["message"]
    assert client.get(url).get_json() == draft


@pytest.mark.parametrize("missing_id", [0, 2])
def test_publish_missing_deposition_returns_json_and_creates_nothing(client, missing_id):
    url = create_draft_with_files(client, "games.csv")
    draft = client.get(url).get_json()

    response = client.post(f"{DEPOSITIONS}/{missing_id}/actions/publish")

    assert response.status_code == 404
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [draft]


def test_repeated_publication_preserves_the_original_doi(client):
    url = create_draft_with_files(client, "games.csv")
    initial = client.post(f"{url}/actions/publish")
    assert initial.status_code == 202

    response = client.post(f"{url}/actions/publish")

    assert response.status_code == 409
    assert response.get_json()["message"]
    assert client.get(url).get_json() == initial.get_json()


def test_deleting_a_published_deposition_preserves_the_record(client):
    url = create_draft_with_files(client, "games.csv", "reviews.csv")
    publication = client.post(f"{url}/actions/publish")
    assert publication.status_code == 202
    published = publication.get_json()
    draft = client.post(DEPOSITIONS, json={}).get_json()

    response = client.delete(url)

    assert response.status_code == 403
    assert response.get_json()["message"]
    detail = client.get(url)
    assert detail.status_code == 200
    assert detail.get_json() == published
    assert client.get(DEPOSITIONS).get_json() == [published, draft]


def test_independent_drafts_have_distinct_concept_identifiers(client):
    first = client.post(DEPOSITIONS, json={"conceptdoi": "client-supplied", "conceptrecid": "123"})
    second = client.post(DEPOSITIONS, json={})

    assert first.status_code == second.status_code == 201
    first_concept = first.get_json()["conceptdoi"]
    second_concept = second.get_json()["conceptdoi"]
    pattern = r"10\.0000/fakenodo\.concept\.[0-9a-f]{32}"
    assert re.fullmatch(pattern, first_concept)
    assert re.fullmatch(pattern, second_concept)
    assert first_concept != second_concept
    first_concept_id = first.get_json()["conceptrecid"]
    second_concept_id = second.get_json()["conceptrecid"]
    assert first_concept_id.isdecimal()
    assert second_concept_id.isdecimal()
    assert first_concept_id not in ("123", second_concept_id)
    assert "doi" not in first.get_json()
    assert "doi" not in second.get_json()


def test_concept_doi_survives_publication_and_metadata_edits(client):
    url = create_draft_with_files(client, "games.csv")
    draft = client.get(url).get_json()
    concept_doi = draft["conceptdoi"]
    concept_id = draft["conceptrecid"]
    payload = {"metadata": {"title": "Updated"}, "conceptdoi": "client-supplied", "conceptrecid": "123"}

    draft_edit = client.put(url, json=payload)
    assert draft_edit.status_code == 200
    assert draft_edit.get_json()["conceptdoi"] == concept_doi
    assert draft_edit.get_json()["conceptrecid"] == concept_id

    publication = client.post(f"{url}/actions/publish")
    assert publication.status_code == 202
    published = publication.get_json()
    assert published["conceptdoi"] == concept_doi
    assert published["conceptrecid"] == concept_id
    assert published["doi"] != concept_doi

    published_edit = client.put(url, json={"metadata": {"title": "Final"}})
    assert published_edit.status_code == 200
    expected = {**published, "metadata": {"title": "Final"}}
    assert published_edit.get_json() == expected
    assert client.get(url).get_json() == expected
    assert client.get(DEPOSITIONS).get_json() == [expected]


def create_published_deposition(client):
    url = create_draft_with_files(client, "games.csv")
    response = client.post(f"{url}/actions/publish")
    assert response.status_code == 202
    return url, response.get_json()


def test_new_version_returns_link_to_an_independent_draft(client):
    url, published = create_published_deposition(client)
    create_published_deposition(client)

    response = client.post(f"{url}/actions/newversion")

    assert response.status_code == 201
    draft_url = response.get_json()["links"]["latest_draft"]
    assert response.get_json() == {**published, "links": {"latest_draft": draft_url}}
    detail = client.get(draft_url)
    assert detail.status_code == 200
    draft = detail.get_json()
    assert draft["id"] != published["id"]
    assert draft["previous_version_id"] == published["id"]
    assert draft["conceptdoi"] == published["conceptdoi"]
    assert draft["conceptrecid"] == published["conceptrecid"]
    assert draft["metadata"] == published["metadata"]
    assert draft["files"] == published["files"]
    assert draft["submitted"] is False
    assert "doi" not in draft

    edit = client.put(draft_url, json={"metadata": {"title": "Second version"}})
    upload = client.post(f"{draft_url}/files", data={"name": "reviews.csv", "file": (BytesIO(b"new"), "reviews.csv")})
    assert edit.status_code == 200
    assert upload.status_code == 201
    edited = client.get(draft_url).get_json()
    assert edited["metadata"] == {"title": "Second version"}
    assert edited["files"] == [*published["files"], upload.get_json()]
    assert client.get(url).get_json() == published


def test_new_version_reuses_pending_draft_until_deleted(client):
    url, _ = create_published_deposition(client)
    action = f"{url}/actions/newversion"
    initial = client.post(action)
    assert initial.status_code == 201
    draft_url = initial.get_json()["links"]["latest_draft"]
    metadata = {"title": "Work in progress"}
    assert client.put(draft_url, json={"metadata": metadata}).status_code == 200

    repeated = client.post(action)

    assert repeated.status_code == 201
    assert repeated.get_json()["links"]["latest_draft"] == draft_url
    assert client.get(draft_url).get_json()["metadata"] == metadata
    assert len(client.get(DEPOSITIONS).get_json()) == 2
    assert client.delete(draft_url).status_code == 204
    recreated = client.post(action)
    assert recreated.status_code == 201
    replacement_url = recreated.get_json()["links"]["latest_draft"]
    assert replacement_url != draft_url
    assert client.get(draft_url).status_code == 404
    assert client.get(replacement_url).status_code == 200
    assert len(client.get(DEPOSITIONS).get_json()) == 2


@pytest.mark.parametrize(("deposition_id", "status"), [(0, 404), (1, 400), (2, 404)])
def test_new_version_rejects_missing_or_unpublished_origins(client, deposition_id, status):
    draft = client.post(DEPOSITIONS, json={}).get_json()

    response = client.post(f"{DEPOSITIONS}/{deposition_id}/actions/newversion")

    assert response.status_code == status
    assert response.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [draft]


def test_new_version_requires_the_latest_publication(client):
    url, published = create_published_deposition(client)
    created = client.post(f"{url}/actions/newversion")
    assert created.status_code == 201
    second_url = created.get_json()["links"]["latest_draft"]
    upload = client.post(f"{second_url}/files", data={"name": "reviews.csv", "file": (BytesIO(b"new"), "reviews.csv")})
    assert upload.status_code == 201
    second_publication = client.post(f"{second_url}/actions/publish")
    assert second_publication.status_code == 202

    rejected = client.post(f"{url}/actions/newversion")

    assert rejected.status_code == 409
    assert rejected.get_json()["message"]
    assert client.get(DEPOSITIONS).get_json() == [published, second_publication.get_json()]
    third = client.post(f"{second_url}/actions/newversion")
    assert third.status_code == 201
    third_url = third.get_json()["links"]["latest_draft"]
    assert client.get(third_url).get_json()["previous_version_id"] == second_publication.get_json()["id"]


@pytest.mark.parametrize(
    ("filename", "content", "replaces_file"),
    [("games.csv", b"edit", True), ("reviews.csv", b"data", False)],
    ids=["replace-same-size", "add-same-content"],
)
def test_publishing_changed_files_assigns_a_new_version_doi(client, filename, content, replaces_file):
    original_url, original = create_published_deposition(client)
    created = client.post(f"{original_url}/actions/newversion")
    assert created.status_code == 201
    version_url = created.get_json()["links"]["latest_draft"]
    upload = client.post(f"{version_url}/files", data={"name": filename, "file": (BytesIO(content), filename)})
    assert upload.status_code == 201
    expected_files = [] if replaces_file else original["files"].copy()
    expected_files.append(upload.get_json())

    response = client.post(f"{version_url}/actions/publish")

    assert response.status_code == 202
    published = response.get_json()
    assert published["id"] != original["id"]
    assert published["doi"] != original["doi"]
    assert published["conceptdoi"] == original["conceptdoi"]
    assert published["conceptrecid"] == original["conceptrecid"]
    assert published["previous_version_id"] == original["id"]
    assert published["submitted"] is True
    assert published["files"] == expected_files
    assert client.get(version_url).get_json() == published
    assert client.get(original_url).get_json() == original
    assert client.get(DEPOSITIONS).get_json() == [original, published]


@pytest.mark.parametrize("reupload", [False, True], ids=["metadata-only", "identical-file-reupload"])
def test_publishing_a_version_with_unchanged_files_keeps_it_in_draft(client, reupload):
    original_url = create_draft_with_files(client, "games.csv", "reviews.csv")
    publication = client.post(f"{original_url}/actions/publish")
    assert publication.status_code == 202
    original = publication.get_json()
    created = client.post(f"{original_url}/actions/newversion")
    assert created.status_code == 201
    version_url = created.get_json()["links"]["latest_draft"]
    metadata = {"title": "Metadata correction"}
    assert client.put(version_url, json={"metadata": metadata}).status_code == 200
    if reupload:
        upload = client.post(
            f"{version_url}/files", data={"name": "games.csv", "file": (BytesIO(b"data"), "games.csv")}
        )
        assert upload.status_code == 201
    draft = client.get(version_url).get_json()

    response = client.post(f"{version_url}/actions/publish")

    assert response.status_code == 409
    assert response.get_json()["message"]
    assert draft["submitted"] is False
    assert "doi" not in draft
    assert client.get(version_url).get_json() == draft
    assert client.get(original_url).get_json() == original
    edited = client.put(original_url, json={"metadata": metadata})
    assert edited.status_code == 200
    assert edited.get_json() == {**original, "metadata": metadata}


def test_public_record_returns_the_published_deposition(client):
    _, published = create_published_deposition(client)

    record_url = f"/records/{published['id']}"
    response = client.get(record_url, query_string={"doi": published["doi"]})
    stale = client.get(record_url, query_string={"doi": "10.0000/fakenodo.old-publication"})

    assert stale.status_code == 404

    assert response.status_code == 200
    assert response.get_json() == published


def test_public_record_hides_initial_and_version_drafts(client):
    deposition_url = create_draft_with_files(client, "games.csv")
    deposition_id = client.get(deposition_url).get_json()["id"]
    record_url = f"/records/{deposition_id}"
    missing = client.get("/records/0")

    initial_draft = client.get(record_url)
    assert initial_draft.status_code == missing.status_code == 404
    assert initial_draft.get_json() == missing.get_json()

    publication = client.post(f"{deposition_url}/actions/publish")
    assert publication.status_code == 202
    version = client.post(f"{deposition_url}/actions/newversion")
    assert version.status_code == 201
    draft = client.get(version.get_json()["links"]["latest_draft"]).get_json()

    version_record = client.get(f"/records/{draft['id']}")
    assert version_record.status_code == 404
    assert version_record.get_json() == missing.get_json()
    assert client.get(record_url).get_json() == publication.get_json()


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_public_record_rejects_write_methods(client, method):
    _, published = create_published_deposition(client)
    record_url = f"/records/{published['id']}"

    response = client.open(record_url, method=method)

    assert response.status_code == 405
    assert client.get(record_url).get_json() == published
