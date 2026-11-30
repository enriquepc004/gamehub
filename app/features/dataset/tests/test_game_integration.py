"""HTTP integration tests for the GameHub dataset routes."""

import io
from zipfile import ZipFile

import pytest

from app import db
from app.features.auth.models import User
from app.features.dataset.models import DSMetaData, GameDataset, GameDatasetFile, PublicationType

pytestmark = pytest.mark.integration


def _make_game_dataset(test_app, doi="10.1234/steam", file_names=("games.csv",)):
    with test_app.app_context():
        owner = User(email="owner@example.com", password="secret")
        db.session.add(owner)
        db.session.flush()
        dataset = GameDataset(
            user_id=owner.id,
            ds_meta_data=DSMetaData(
                title="Steam games",
                description="Steam dataset",
                publication_type=PublicationType.NONE,
                dataset_doi=doi,
                tags="steam,indie",
            ),
            files=[GameDatasetFile(name=name, checksum="abc", size=10) for name in file_names],
        )
        db.session.add(dataset)
        db.session.commit()
        return dataset.id, owner.id


def test_download_game_dataset_zips_its_csv_files(test_client, monkeypatch, tmp_path):
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    dataset_id, owner_id = _make_game_dataset(test_client.application, file_names=("a.csv", "b.csv"))
    folder = tmp_path / "uploads" / f"user_{owner_id}" / f"game_dataset_{dataset_id}"
    folder.mkdir(parents=True)
    (folder / "a.csv").write_text("app_id,name\n1,A\n")
    (folder / "b.csv").write_text("app_id,name\n2,B\n")

    response = test_client.get(f"/dataset/game/download/{dataset_id}")

    assert response.status_code == 200
    assert response.mimetype == "application/zip"
    with ZipFile(io.BytesIO(response.data)) as archive:
        assert sorted(archive.namelist()) == [
            f"game_dataset_{dataset_id}/a.csv",
            f"game_dataset_{dataset_id}/b.csv",
        ]
        assert archive.read(f"game_dataset_{dataset_id}/a.csv") == b"app_id,name\n1,A\n"


def test_download_game_dataset_returns_404_for_an_unknown_dataset(test_client):
    assert test_client.get("/dataset/game/download/999").status_code == 404


def test_doi_page_shows_a_game_dataset(test_client):
    dataset_id, _ = _make_game_dataset(test_client.application, file_names=("a.csv", "b.csv"))

    response = test_client.get("/doi/10.1234/steam/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Steam games" in page
    assert "GameHub" in page
    assert "a.csv" in page and "b.csv" in page
    assert f"/dataset/game/download/{dataset_id}" in page


def test_doi_page_still_returns_404_for_an_unknown_doi(test_client):
    _make_game_dataset(test_client.application)

    assert test_client.get("/doi/10.1234/unknown/").status_code == 404
