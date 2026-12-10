"""HTTP integration tests for GameHub CSV upload and Zenodo synchronization."""

import io
import os
from unittest.mock import Mock

import pytest

from app import db
from app.features.auth.repositories import UserRepository
from app.features.dataset.game_csv_validator import GAMEHUB_COLUMNS
from app.features.dataset.models import GameDataset
from app.features.dataset.services import GameDataSetService
from app.features.zenodo import services as zenodo_services

pytestmark = pytest.mark.integration

HEADER = ",".join(GAMEHUB_COLUMNS)
STEAM_CSV = (
    HEADER + "\n"
    '730,Counter-Strike 2,2012-08-21,0,true,false,true,Valve,"Action,Indie",Valve,Multi-player,FPS,83,7000,1000\n'
    "570,Dota 2,2013-07-09,0,true,true,true,Valve,Strategy,Valve,Multi-player,MOBA,90,1500,300\n"
).encode()
INDIE_CSV = (
    "app_id,name,release_date,price,windows,mac,linux,developers,genres\n"
    "105600,Terraria,2011-05-16,9.99,true,true,true,Re-Logic,Adventure\n"
).encode()
ZENODO_API_URL = "http://fakenodo:5000/api/deposit/depositions"
DEPOSITION_ID = 42
DATASET_DOI = "10.0000/fakenodo.games"


@pytest.fixture(autouse=True)
def zenodo_http(monkeypatch):
    """Keep Zenodo HTTP calls inside this test module."""
    monkeypatch.setenv("ZENODO_API_URL", ZENODO_API_URL)
    monkeypatch.delenv("ZENODO_ACCESS_TOKEN", raising=False)
    deposition_url = f"{ZENODO_API_URL}/{DEPOSITION_ID}"
    post_responses = {
        ZENODO_API_URL: (201, {"id": DEPOSITION_ID, "conceptrecid": "41"}),
        f"{deposition_url}/files": (201, {}),
        f"{deposition_url}/actions/publish": (202, {"submitted": True, "doi": DATASET_DOI}),
    }

    def post(url, **kwargs):
        status, data = post_responses[url]
        return Mock(status_code=status, json=lambda: data)

    def get(url, **kwargs):
        assert url == deposition_url
        return Mock(status_code=200, json=lambda: {"doi": DATASET_DOI})

    http = Mock(spec_set=["post", "get"], post=Mock(side_effect=post), get=Mock(side_effect=get))
    monkeypatch.setattr(zenodo_services, "requests", http)
    return http


@pytest.fixture
def workdir(monkeypatch, tmp_path):
    # The temp folder is relative to the cwd and the final folder to WORKING_DIR.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    return tmp_path


def _signup(test_client, email="gamer@example.com"):
    response = test_client.post(
        "/signup/",
        data={"email": email, "password": "gamerpass", "name": "Gabe", "surname": "Gamer"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    with test_client.application.app_context():
        return UserRepository().get_by_email(email)


def _upload_csv(test_client, content, filename):
    return test_client.post(
        "/dataset/game/file/upload",
        data={"file": (io.BytesIO(content), filename)},
        content_type="multipart/form-data",
    )


def _dataset_form(*filenames, **overrides):
    data = {"title": "Steam classics", "desc": "Famous Steam games", "publication_type": "none", "tags": "steam"}
    data.update({f"csv_files-{i}": name for i, name in enumerate(filenames)})
    data.update(overrides)
    return data


def test_game_upload_page_redirects_anonymous_visitors_to_login(test_client):
    response = test_client.get("/dataset/game/upload", follow_redirects=False)

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_game_upload_page_renders_the_csv_dropzone(test_client):
    _signup(test_client)

    response = test_client.get("/dataset/game/upload")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Upload</b> GameHub dataset" in body
    assert "acceptedFiles: '.csv'" in body
    assert 'id="basic_info_form"' in body


def test_valid_csv_is_validated_and_stored_in_the_temp_folder(test_client, workdir):
    user = _signup(test_client)

    response = _upload_csv(test_client, STEAM_CSV, "steam.csv")

    assert response.status_code == 200
    assert response.get_json()["filename"] == "steam.csv"
    assert os.path.isfile(workdir / "uploads" / "temp" / str(user.id) / "steam.csv")


def test_repeated_csv_names_are_disambiguated(test_client, workdir):
    _signup(test_client)

    _upload_csv(test_client, STEAM_CSV, "steam.csv")
    second = _upload_csv(test_client, STEAM_CSV, "steam.csv")

    assert second.get_json()["filename"] == "steam (1).csv"


def test_csv_missing_mandatory_columns_is_rejected_before_being_stored(test_client, workdir):
    user = _signup(test_client)

    response = _upload_csv(test_client, b"app_id,name\n1,Game\n", "broken.csv")

    assert response.status_code == 400
    payload = response.get_json()
    assert payload["message"] == "broken.csv is not a valid GameHub CSV"
    assert payload["errors"][0].startswith("broken.csv: missing mandatory columns: release_date, price")
    assert not os.path.exists(workdir / "uploads" / "temp" / str(user.id) / "broken.csv")


def test_csv_with_invalid_values_reports_line_and_column(test_client, workdir):
    _signup(test_client)
    content = INDIE_CSV.replace(b"2011-05-16", b"16/05/2011")

    response = _upload_csv(test_client, content, "indie.csv")

    assert response.status_code == 400
    assert response.get_json()["errors"] == [
        "indie.csv, line 2, column 'release_date': '16/05/2011' must be a valid date with the format YYYY-MM-DD"
    ]


@pytest.mark.parametrize("filename", ["games.txt", "model.uvl"])
def test_non_csv_files_are_rejected(test_client, workdir, filename):
    _signup(test_client)

    response = _upload_csv(test_client, STEAM_CSV, filename)

    assert response.status_code == 400
    assert response.get_json()["message"] == "No valid file: only .csv files are accepted"


def test_game_dataset_is_created_with_multiple_csv_files(test_client, workdir, zenodo_http):
    user = _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")
    _upload_csv(test_client, INDIE_CSV, "indie.csv")
    uploaded_files = {}
    post = zenodo_http.post.side_effect

    def capture_upload(url, **kwargs):
        if "files" in kwargs:
            uploaded_files[kwargs["data"]["name"]] = kwargs["files"]["file"].read()
        return post(url, **kwargs)

    zenodo_http.post.side_effect = capture_upload

    response = test_client.post("/dataset/game/upload", data=_dataset_form("steam.csv", "indie.csv"))

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["message"] == "GameHub dataset uploaded successfully"
    deposition_url = f"{ZENODO_API_URL}/{DEPOSITION_ID}"
    assert [(call[0], call.args[0]) for call in zenodo_http.mock_calls] == [
        ("post", ZENODO_API_URL),
        ("post", f"{deposition_url}/files"),
        ("post", f"{deposition_url}/files"),
        ("post", f"{deposition_url}/actions/publish"),
        ("get", deposition_url),
    ]
    create_call = zenodo_http.post.call_args_list[0]
    assert create_call.kwargs["params"] == {"access_token": None}
    assert create_call.kwargs["json"] == {
        "metadata": {
            "title": "Steam classics",
            "description": "Famous Steam games",
            "upload_type": "dataset",
            "creators": [{"name": "Gamer, Gabe"}],
            "keywords": ["steam", "uvlhub"],
            "access_right": "open",
            "license": "CC-BY-4.0",
        },
    }
    assert uploaded_files == {"steam.csv": STEAM_CSV, "indie.csv": INDIE_CSV}
    with test_client.application.app_context():
        dataset = db.session.query(GameDataset).filter_by(user_id=user.id).one()
        assert dataset.ds_meta_data.title == "Steam classics"
        assert dataset.ds_meta_data.authors[0].name == "Gamer, Gabe"
        assert dataset.ds_meta_data.deposition_id == DEPOSITION_ID
        assert dataset.ds_meta_data.dataset_doi == DATASET_DOI
        assert sorted(f.name for f in dataset.files) == ["indie.csv", "steam.csv"]
        assert {f.name: f.size for f in dataset.files} == {"steam.csv": len(STEAM_CSV), "indie.csv": len(INDIE_CSV)}

        folder = GameDataSetService.get_folder(dataset)
        assert sorted(os.listdir(folder)) == ["indie.csv", "steam.csv"]
    assert os.listdir(workdir / "uploads" / "temp" / str(user.id)) == []
    assert response.get_json()["redirect_url"] == f"/doi/{DATASET_DOI}/"
    assert test_client.get(response.get_json()["redirect_url"]).status_code == 200


@pytest.mark.parametrize(
    ("failure", "posts", "doi_lookups"),
    [("creation", 1, 0), ("second-upload", 3, 0), ("publication", 4, 0), ("missing-doi", 4, 1)],
)
def test_failed_synchronization_keeps_game_dataset_local(
    test_client, workdir, zenodo_http, failure, posts, doi_lookups
):
    user = _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")
    _upload_csv(test_client, INDIE_CSV, "indie.csv")
    post = zenodo_http.post.side_effect

    def reject_at_expected_step(url, **kwargs):
        if failure != "missing-doi" and zenodo_http.post.call_count == posts:
            return Mock(status_code=500, json=lambda: {"message": "Service unavailable"})
        return post(url, **kwargs)

    zenodo_http.post.side_effect = reject_at_expected_step
    if failure == "missing-doi":
        zenodo_http.get.side_effect = None
        zenodo_http.get.return_value = Mock(status_code=200, json=lambda: {})

    response = test_client.post("/dataset/game/upload", data=_dataset_form("steam.csv", "indie.csv"))

    assert response.status_code == 200
    payload = response.get_json()
    assert "saved locally" in payload["message"]
    assert zenodo_http.post.call_count == posts
    assert zenodo_http.get.call_count == doi_lookups
    with test_client.application.app_context():
        dataset = db.session.query(GameDataset).filter_by(user_id=user.id).one()
        assert dataset.ds_meta_data.dataset_doi is None
        assert dataset.ds_meta_data.deposition_id is None
        folder = GameDataSetService.get_folder(dataset)
        assert sorted(os.listdir(folder)) == ["indie.csv", "steam.csv"]
        assert payload["redirect_url"] == f"/dataset/game/{dataset.id}/"

    preview = test_client.get(payload["redirect_url"])
    assert preview.status_code == 200
    assert payload["message"] in preview.get_data(as_text=True)


def test_game_dataset_requires_at_least_one_csv(test_client, workdir, zenodo_http):
    _signup(test_client)

    response = test_client.post("/dataset/game/upload", data=_dataset_form())

    assert response.status_code == 400
    assert "at least one valid CSV file must be uploaded" in response.get_json()["message"]
    zenodo_http.post.assert_not_called()
    zenodo_http.get.assert_not_called()


def test_game_dataset_requires_title_and_description(test_client, workdir):
    _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")

    response = test_client.post("/dataset/game/upload", data=_dataset_form("steam.csv", title="", desc=""))

    message = response.get_json()["message"]
    assert response.status_code == 400
    assert "title: This field is required." in message
    assert "desc: This field is required." in message


@pytest.mark.parametrize(
    "filename, message",
    [
        ("missing.csv", "missing.csv was not found, please upload it again"),
        ("../../secret.csv", "Invalid file name: ../../secret.csv"),
        ("..\\secret.csv", "Invalid file name: ..\\secret.csv"),
        ("notes.txt", "Invalid file name: notes.txt"),
    ],
)
def test_game_dataset_rejects_files_that_were_not_uploaded(test_client, workdir, filename, message):
    user = _signup(test_client)

    response = test_client.post("/dataset/game/upload", data=_dataset_form(filename))

    assert response.status_code == 400
    assert response.get_json()["message"] == message
    with test_client.application.app_context():
        assert db.session.query(GameDataset).filter_by(user_id=user.id).count() == 0


def test_game_dataset_rejects_the_same_csv_twice(test_client, workdir):
    _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")

    response = test_client.post("/dataset/game/upload", data=_dataset_form("steam.csv", "steam.csv"))

    assert response.status_code == 400
    assert response.get_json()["message"] == "The same CSV file was submitted more than once"


def test_game_dataset_revalidates_temp_files_before_storing_them(test_client, workdir):
    user = _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")
    # The temp file is tampered with after the Dropzone validation.
    (workdir / "uploads" / "temp" / str(user.id) / "steam.csv").write_bytes(b"app_id\n1\n")

    response = test_client.post("/dataset/game/upload", data=_dataset_form("steam.csv"))

    assert response.status_code == 400
    assert "missing mandatory columns" in response.get_json()["message"]
    with test_client.application.app_context():
        assert db.session.query(GameDataset).count() == 0


def test_uploaded_csv_can_be_deleted_from_the_temp_folder(test_client, workdir):
    _signup(test_client)
    _upload_csv(test_client, STEAM_CSV, "steam.csv")

    response = test_client.post("/dataset/file/delete", json={"file": "steam.csv"})

    assert response.status_code == 200
