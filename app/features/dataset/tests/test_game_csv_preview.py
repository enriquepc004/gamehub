import pytest
from bs4 import BeautifulSoup

from app import db
from app.features.auth.models import User
from app.features.dataset.models import DSMetaData, GameDataset, GameDatasetFile, PublicationType

pytestmark = pytest.mark.integration


@pytest.fixture
def game_csvs(test_client, monkeypatch, tmp_path):
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    with test_client.application.app_context():
        owner = User(email="preview@example.com", password="secret")
        db.session.add(owner)
        db.session.flush()
        dataset = GameDataset(
            user_id=owner.id,
            ds_meta_data=DSMetaData(
                title="Steam games",
                description="Steam dataset",
                publication_type=PublicationType.NONE,
                dataset_doi="10.1234/preview",
            ),
            files=[GameDatasetFile(name=name, checksum="abc", size=10) for name in ("a.csv", "b.csv", "missing.csv")],
        )
        db.session.add(dataset)
        db.session.commit()
        folder = tmp_path / "uploads" / f"user_{owner.id}" / f"game_dataset_{dataset.id}"
        file_ids = {file.name: file.id for file in dataset.files}

    folder.mkdir(parents=True)
    (folder / "a.csv").write_text(
        "app_id, name ,release_date,price,windows,mac,linux,developers,genres,"
        "metacritic_score,positive_reviews,negative_reviews\n"
        '1,<Indie>,2025-01-01,0,true,false,true,"Studio A, Studio B","Action, Indie",0,15,0\n',
        encoding="utf-8-sig",
    )
    with (folder / "b.csv").open("w", encoding="utf-8") as csv_file:
        csv_file.write("name\n")
        for i in range(10_000):
            csv_file.write(f"Game {i}\n")

    return "/doi/10.1234/preview/", file_ids


def test_preview_selects_one_csv_and_limits_the_rows(test_client, game_csvs):
    url, file_ids = game_csvs
    default = test_client.get(url)
    assert default.status_code == 200
    page = BeautifulSoup(default.data, "html.parser")
    assert page.select_one("#csv-preview-filename").text == "a.csv"
    assert [cell.text for cell in page.select("tbody td")] == [
        "<Indie>",
        "2025-01-01",
        "0",
        "Studio A, Studio B",
        "Action, Indie",
        "0",
        "15",
        "0",
    ]
    assert page.find("indie") is None

    selected = test_client.get(url, query_string={"csv": file_ids["b.csv"]})
    assert selected.status_code == 200
    page = BeautifulSoup(selected.data, "html.parser")
    assert page.select_one("#csv-preview-filename").text == "b.csv"
    assert len(page.select("tbody tr")) == 50
    assert page.select("tbody tr")[-1].select_one("td").text == "Game 49"
    assert "Showing the first 50 games." in page.get_text()


def test_unavailable_csv_keeps_the_file_selector_available(test_client, game_csvs):
    url, file_ids = game_csvs
    response = test_client.get(url, query_string={"csv": file_ids["missing.csv"]})

    assert response.status_code == 200
    page = BeautifulSoup(response.data, "html.parser")
    assert "This CSV file could not be previewed." in page.get_text()
    assert len(page.select("#gamehub-csv option")) == 3
    assert test_client.get(url, query_string={"csv": "not-a-file-id"}).status_code == 404


def test_unpublished_preview_is_only_available_to_the_owner(test_client, game_csvs):
    with test_client.application.app_context():
        dataset = GameDataset.query.join(GameDataset.ds_meta_data).filter_by(dataset_doi="10.1234/preview").one()
        dataset.ds_meta_data.dataset_doi = None
        db.session.commit()
        dataset_id = dataset.id

    url = f"/dataset/game/{dataset_id}/"
    assert test_client.get(url).status_code == 302

    login = test_client.post("/login", data={"email": "preview@example.com", "password": "secret"})
    assert login.status_code == 302
    response = test_client.get(url)
    assert response.status_code == 200
    assert BeautifulSoup(response.data, "html.parser").select_one("#csv-preview-filename").text == "a.csv"
