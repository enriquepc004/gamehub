"""HTTP integration tests for the GameHub dataset routes."""

import io
from xml.etree import ElementTree
from zipfile import ZipFile

import mistune
import pytest
from bs4 import BeautifulSoup

from app import db
from app.features.auth.models import User
from app.features.dataset.models import (
    DataSet,
    DSDownloadRecord,
    DSMetaData,
    GameDataset,
    GameDatasetFile,
    PublicationType,
)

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


def test_game_dataset_badge_counts_downloads_from_the_csv_route(test_client, monkeypatch, tmp_path):
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    dataset_id, owner_id = _make_game_dataset(test_client.application)
    folder = tmp_path / "uploads" / f"user_{owner_id}" / f"game_dataset_{dataset_id}"
    folder.mkdir(parents=True)
    (folder / "games.csv").write_text("app_id,name\n1,A\n")

    with test_client.application.app_context():
        uvl_dataset = DataSet(
            id=dataset_id,
            user_id=owner_id,
            ds_meta_data=DSMetaData(title="UVL dataset", description="UVL", publication_type=PublicationType.NONE),
        )
        db.session.add(uvl_dataset)
        db.session.flush()
        db.session.add(DSDownloadRecord(dataset_id=dataset_id, download_cookie="uvl"))
        db.session.commit()

    path = f"/dataset/game/download/{dataset_id}"
    assert test_client.head(path).status_code == 200
    assert test_client.get(path).status_code == 200
    assert test_client.get(path).status_code == 200
    with test_client.application.test_client() as other_visitor:
        assert other_visitor.get(path).status_code == 200

    response = test_client.get("/doi/10.1234/steam/badge.svg")

    assert response.status_code == 200
    badge = ElementTree.fromstring(response.data)
    assert [label.text for label in badge.findall(".//{*}text")] == ["Steam games", "10.1234/steam", "2 downloads"]


def test_doi_page_shows_a_game_dataset(test_client):
    dataset_id, _ = _make_game_dataset(test_client.application, file_names=("a.csv", "b.csv"))

    response = test_client.get("/doi/10.1234/steam/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Steam games" in page
    assert "GameHub" in page
    assert "a.csv" in page and "b.csv" in page
    assert f"/dataset/game/download/{dataset_id}" in page


def test_game_dataset_badge_embed_links_use_the_public_https_urls(test_client, monkeypatch):
    doi = "10.1234/steam)&copy;"
    _make_game_dataset(test_client.application, doi=doi)
    monkeypatch.setitem(test_client.application.config, "DOMAIN", "gamehub.example")
    monkeypatch.setitem(test_client.application.config, "PUBLIC_URL_SCHEME", "https")

    dataset_path = f"/doi/{doi}/"
    image_path = f"{dataset_path}badge.svg"
    response = test_client.get(dataset_path, base_url="http://internal.test")

    assert response.status_code == 200
    page = BeautifulSoup(response.data, "html.parser")
    section = page.select_one('section[aria-labelledby="dataset-badge-heading"]')
    preview = section.select_one("a")
    assert preview["href"] == dataset_path
    assert preview.img["src"] == image_path
    assert test_client.get(preview.img["src"]).mimetype == "image/svg+xml"
    assert test_client.get(dataset_path.removesuffix("/"), base_url="http://internal.test").status_code == 200

    dataset_url = f"https://gamehub.example{dataset_path}"
    image_url = f"https://gamehub.example{image_path}"
    for slug, render in (("markdown", mistune.html), ("html", str)):
        field_id = f"dataset-badge-{slug}"
        field = section.select_one(f"textarea#{field_id}")
        assert field.has_attr("readonly")
        assert section.select_one(f'button[data-copy-badge="{field_id}"]') is not None
        embed = BeautifulSoup(render(field.get_text()), "html.parser").select_one("a")
        assert embed["href"] == dataset_url
        assert embed.img["src"] == image_url
        assert embed.img["alt"] == "GameHub dataset badge"


def test_doi_page_still_returns_404_for_an_unknown_doi(test_client):
    _make_game_dataset(test_client.application)

    assert test_client.get("/doi/10.1234/unknown/").status_code == 404
