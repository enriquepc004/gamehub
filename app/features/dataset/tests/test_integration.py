"""HTTP integration tests for dataset via the Flask test client.

Covers the HTML routes (list / DOI landing page / unsynchronized view / temp
file endpoints) as well as the ``/api/v1/datasets`` REST resource.
"""

import io
from datetime import datetime, timezone
from types import SimpleNamespace
from xml.etree import ElementTree

import cachelib.simple
import pytest

from app import db
from app.features.auth.repositories import UserRepository
from app.features.dataset.models import DSDownloadRecord, PublicationType
from app.features.dataset.repositories import DataSetRepository, DOIMappingRepository, DSMetaDataRepository
from app.features.featuremodel.repositories import FeatureModelRepository, FMMetaDataRepository
from app.features.hubfile.repositories import HubfileRepository

pytestmark = pytest.mark.integration


def _signup(test_client, email="owner@example.com", password="ownerpass"):
    """Register a user through the auth blueprint; the response leaves them logged in."""
    response = test_client.post(
        "/signup/",
        data={"email": email, "password": password, "name": "Olivia", "surname": "Owner"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    with test_client.application.app_context():
        return UserRepository().get_by_email(email).id


def _make_dataset(user_id, title="Sample dataset", doi=None, tags="tag1,tag2", deposition_id=7):
    meta = DSMetaDataRepository().create(
        title=title,
        description=f"Description for {title}",
        publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
        dataset_doi=doi,
        deposition_id=deposition_id,
        tags=tags,
    )
    return DataSetRepository().create(
        user_id=user_id,
        ds_meta_data_id=meta.id,
        created_at=datetime.now(timezone.utc),
    )


def _attach_file(dataset, name="file1.uvl", size=2048):
    fm_meta = FMMetaDataRepository().create(
        uvl_filename=name,
        title="Feature model",
        description="A feature model",
        publication_type=PublicationType.SOFTWARE_DOCUMENTATION,
    )
    feature_model = FeatureModelRepository().create(data_set_id=dataset.id, fm_meta_data_id=fm_meta.id)
    return HubfileRepository().create(name=name, checksum="deadbeef", size=size, feature_model_id=feature_model.id)


def test_upload_page_redirects_anonymous_visitors_to_login(test_client):
    response = test_client.get("/dataset/upload", follow_redirects=False)

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_list_dataset_shows_only_the_logged_in_users_datasets(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        stranger = UserRepository().create(email="stranger@example.com", password="pass")
        _make_dataset(user_id, title="My published dataset", doi="10.1234/mine")
        _make_dataset(user_id, title="My local dataset")
        _make_dataset(stranger.id, title="Somebody elses dataset", doi="10.1234/theirs")

    response = test_client.get("/dataset/list")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "My published dataset" in body
    assert "My local dataset" in body
    assert "Somebody elses dataset" not in body


def test_unsynchronized_dataset_page_renders_for_its_owner(test_client, monkeypatch):
    monkeypatch.setenv("ZENODO_API_URL", "http://fakenodo:5000/api/deposit/depositions")
    user_id = _signup(test_client)
    with test_client.application.app_context():
        dataset_id = _make_dataset(user_id, title="Work in progress").id

    response = test_client.get(f"/dataset/unsynchronized/{dataset_id}/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Work in progress" in body
    assert "Data Management Plan" in body
    assert "dataset-badge-heading" not in body
    assert "Zenodo record" not in body and "Fakenodo record" not in body


def test_unsynchronized_dataset_page_404s_once_the_dataset_has_a_doi(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        dataset_id = _make_dataset(user_id, title="Published", doi="10.1234/published").id

    assert test_client.get(f"/dataset/unsynchronized/{dataset_id}/").status_code == 404


def test_doi_landing_page_renders_the_dataset_and_sets_a_view_cookie(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, title="Findable dataset", doi="10.1234/findable")

    response = test_client.get("/doi/10.1234/findable/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Findable dataset" in body
    assert "view_cookie" in response.headers.get("Set-Cookie", "")


@pytest.mark.parametrize(
    ("api_url", "doi", "expected_link"),
    [
        (
            "http://fakenodo:5000/api/deposit/depositions",
            "10.0000/fakenodo.record-link",
            "/fakenodo/records/7?doi=10.0000%2Ffakenodo.record-link",
        ),
        (
            "https://sandbox.zenodo.org/api/deposit/depositions",
            "10.5281/zenodo.7",
            "https://sandbox.zenodo.org/records/7",
        ),
        ("https://zenodo.org/api/deposit/depositions", "10.5281/zenodo.7", "https://zenodo.org/records/7"),
    ],
    ids=["fakenodo", "sandbox", "production"],
)
def test_doi_landing_page_links_to_the_configured_record(test_client, monkeypatch, api_url, doi, expected_link):
    monkeypatch.setenv("ZENODO_API_URL", api_url)

    def check_record(url, **kwargs):
        assert url == f"http://fakenodo:5000{expected_link.removeprefix('/fakenodo')}"
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr("app.features.zenodo.configuration.requests.head", check_record)
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, doi=doi)

    response = test_client.get(f"/doi/{doi}/")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    expected_label = "Fakenodo record" if expected_link.startswith("/fakenodo/") else "Zenodo record"
    assert expected_label in body
    assert f'href="{expected_link}"' in body


@pytest.mark.parametrize(
    ("api_url", "deposition_id"),
    [("http://fakenodo:5000/api/deposit/depositions", None), ("", 7)],
    ids=["missing-deposition-id", "invalid-api-url"],
)
def test_doi_landing_page_hides_unavailable_record_links(test_client, monkeypatch, api_url, deposition_id):
    monkeypatch.setenv("ZENODO_API_URL", api_url)
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, doi="10.1234/record-link", deposition_id=deposition_id)

    response = test_client.get("/doi/10.1234/record-link/")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Zenodo record" not in body and "Fakenodo record" not in body


def test_doi_landing_page_hides_legacy_sample_record(test_client, monkeypatch):
    monkeypatch.setenv("ZENODO_API_URL", "https://zenodo.org/api/deposit/depositions")
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, doi="10.1234/dataset1", deposition_id=1)

    response = test_client.get("/doi/10.1234/dataset1/")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Zenodo record" not in body and "Fakenodo record" not in body


def test_doi_landing_page_renders_a_dataset_without_tags(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, title="Untagged dataset", doi="10.1234/untagged", tags=None)

    response = test_client.get("/doi/10.1234/untagged/")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Untagged dataset" in body


def test_uvl_dataset_page_shows_embed_snippets_with_the_request_origin(test_client, monkeypatch):
    with test_client.application.app_context():
        owner = UserRepository().create(email="owner@example.com", password="pass")
        _make_dataset(owner.id, doi="10.1234/embed-uvl")
    monkeypatch.setitem(test_client.application.config, "DOMAIN", None)
    monkeypatch.setitem(test_client.application.config, "PUBLIC_URL_SCHEME", None)

    response = test_client.get("/doi/10.1234/embed-uvl/", base_url="https://gamehub.test")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert 'id="dataset-badge-markdown"' in page
    assert 'id="dataset-badge-html"' in page
    assert "https://gamehub.test/doi/10.1234/embed-uvl/badge.svg" in page


def test_doi_landing_page_redirects_a_superseded_doi(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        _make_dataset(user_id, title="Findable dataset", doi="10.5678/new")
        DOIMappingRepository().create(dataset_doi_old="10.1234/old", dataset_doi_new="10.5678/new")

    response = test_client.get("/doi/10.1234/old/", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/doi/10.5678/new/")


def test_doi_landing_page_404s_for_an_unknown_doi(test_client):
    assert test_client.get("/doi/10.1234/does-not-exist/").status_code == 404


def test_doi_badge_returns_valid_svg_with_escaped_metadata_and_dataset_downloads(test_client):
    title = 'Café & "games" <demo/>\x01'
    doi = "10.1234/collections/games&tools"
    with test_client.application.app_context():
        owner = UserRepository().create(email="owner@example.com", password="pass")
        dataset = _make_dataset(owner.id, title=title, doi=doi)
        other_dataset = _make_dataset(owner.id, doi="10.1234/other")
        db.session.add_all(
            [
                DSDownloadRecord(dataset_id=dataset.id, download_cookie="first"),
                DSDownloadRecord(dataset_id=dataset.id, download_cookie="second"),
                DSDownloadRecord(dataset_id=other_dataset.id, download_cookie="third"),
            ]
        )
        db.session.commit()

    response = test_client.get(f"/doi/{doi}/badge.svg")

    assert response.status_code == 200
    assert response.mimetype == "image/svg+xml"
    badge = ElementTree.fromstring(response.data)
    assert badge.tag == "{http://www.w3.org/2000/svg}svg"
    assert [label.text for label in badge.findall(".//{*}text")] == [title.replace("\x01", "�"), doi, "2 downloads"]
    assert badge.find(".//{*}demo") is None
    assert "Set-Cookie" not in response.headers


def test_doi_badge_shows_a_short_title_and_refreshes_when_cache_expires(test_client, monkeypatch):
    now = 1000
    monkeypatch.setattr(cachelib.simple, "time", lambda: now)
    title = "A dataset with a title that is too long to fit in the badge"
    doi = "10.1234/badge-cache"
    with test_client.application.app_context():
        owner = UserRepository().create(email="owner@example.com", password="pass")
        dataset_id = _make_dataset(owner.id, title=title, doi=doi).id

    path = f"/doi/{doi}/badge.svg"
    initial = test_client.get(path)
    assert initial.status_code == 200
    assert initial.cache_control.public
    assert initial.cache_control.max_age == 60
    badge = ElementTree.fromstring(initial.data)
    assert title in badge.find("{*}title").text
    assert [label.text for label in badge.findall(".//{*}text")] == [title[:39].rstrip() + "…", doi, "0 downloads"]

    with test_client.application.app_context():
        db.session.add(DSDownloadRecord(dataset_id=dataset_id, download_cookie="new-download"))
        db.session.commit()

    assert test_client.get(path).data == initial.data
    now += initial.cache_control.max_age
    badge = ElementTree.fromstring(test_client.get(path).data)
    assert badge.findall(".//{*}text")[-1].text == "1 download"


def test_doi_badge_404s_for_an_unknown_doi(test_client):
    assert test_client.get("/doi/10.1234/missing-badge/badge.svg").status_code == 404


def test_doi_badge_redirects_a_superseded_doi_to_the_new_badge(test_client):
    with test_client.application.app_context():
        owner = UserRepository().create(email="owner@example.com", password="pass")
        _make_dataset(owner.id, doi="10.5678/new-badge")
        DOIMappingRepository().create(dataset_doi_old="10.1234/old-badge", dataset_doi_new="10.5678/new-badge")

    response = test_client.get("/doi/10.1234/old-badge/badge.svg", follow_redirects=True)

    assert response.status_code == 200
    assert response.history[0].status_code == 302
    assert response.request.path == "/doi/10.5678/new-badge/badge.svg"
    assert ElementTree.fromstring(response.data).findall(".//{*}text")[1].text == "10.5678/new-badge"


def test_upload_dataset_rejects_a_form_that_fails_validation(test_client):
    _signup(test_client)

    response = test_client.post("/dataset/upload", data={"title": "", "desc": ""})

    assert response.status_code == 400
    errors = response.get_json()["message"]
    assert "title" in errors
    assert "desc" in errors


def test_temp_file_upload_rejects_anything_that_is_not_uvl(test_client, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    _signup(test_client)

    response = test_client.post(
        "/dataset/file/upload",
        data={"file": (io.BytesIO(b"not a model"), "notes.txt")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == "No valid file"


def test_temp_uvl_file_can_be_uploaded_and_then_deleted(test_client, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    _signup(test_client)

    upload = test_client.post(
        "/dataset/file/upload",
        data={"file": (io.BytesIO(b"features\n\tRoot\n"), "model.uvl")},
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200
    filename = upload.get_json()["filename"]
    assert filename == "model.uvl"

    deleted = test_client.post("/dataset/file/delete", json={"file": filename})
    assert deleted.status_code == 200
    assert deleted.get_json()["message"] == "File deleted successfully"

    # The file is gone, so a second delete reports it as missing.
    missing = test_client.post("/dataset/file/delete", json={"file": filename})
    assert missing.status_code == 404
    assert missing.get_json()["error"] == "Error: File not found"


def test_temp_file_delete_redirects_anonymous_visitors_to_login(test_client):
    response = test_client.post("/dataset/file/delete", json={"file": "model.uvl"}, follow_redirects=False)

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_api_lists_every_dataset_with_its_files(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        first = _make_dataset(user_id, title="First dataset", doi="10.1234/first")
        file_id = _attach_file(first, name="file1.uvl", size=2048).id
        _make_dataset(user_id, title="Second dataset")

    response = test_client.get("/api/v1/datasets/")
    payload = response.get_json()

    assert response.status_code == 200
    assert {item["name"] for item in payload["items"]} == {"First dataset", "Second dataset"}

    published = next(item for item in payload["items"] if item["name"] == "First dataset")
    assert published["doi"].endswith("/doi/10.1234/first")
    assert published["files"] == [{"file_id": file_id, "file_name": "file1.uvl", "size": "2.0 KB"}]
    assert "created" in published


def test_api_returns_a_single_dataset_or_404(test_client):
    user_id = _signup(test_client)
    with test_client.application.app_context():
        dataset_id = _make_dataset(user_id, title="Only dataset", doi="10.1234/only").id

    found = test_client.get(f"/api/v1/datasets/{dataset_id}")
    assert found.status_code == 200
    assert found.get_json()["dataset_id"] == dataset_id
    assert found.get_json()["name"] == "Only dataset"
    assert found.get_json()["files"] == []

    missing = test_client.get(f"/api/v1/datasets/{dataset_id + 999}")
    assert missing.status_code == 404
    assert missing.get_json()["message"] == "DataSet not found"
