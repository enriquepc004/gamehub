import pytest

from app import db
from app.features.auth.models import User
from app.features.dataset.models import BaseDataset, DSMetaData, GameDataset, GameDatasetFile, PublicationType

pytestmark = pytest.mark.repository


@pytest.mark.parametrize("names", [("games.csv",), ("games.csv", "reviews.csv")])
def test_game_dataset_persists_csv_files_and_metadata(test_app, clean_database, names):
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
                tags="steam",
            ),
            files=[GameDatasetFile(name=name, checksum="abc", size=42) for name in names],
        )
        db.session.add(dataset)
        db.session.flush()
        dataset_id = dataset.id
        owner_id = owner.id
        db.session.commit()
        db.session.expunge_all()

        stored = db.session.get(GameDataset, dataset_id)
        assert isinstance(stored, BaseDataset)
        assert stored.user_id == owner_id
        assert stored.ds_meta_data.title == "Steam games"
        assert sorted(file.name for file in stored.files) == sorted(names)
        assert all(file.game_dataset_id == dataset_id for file in stored.files)


def test_game_dataset_to_dict_describes_it_like_a_uvl_dataset(test_app, clean_database, monkeypatch):
    monkeypatch.setenv("ZENODO_API_URL", "http://fakenodo:5000/api/deposit/depositions")
    with test_app.app_context():
        owner = User(email="owner@example.com", password="secret")
        db.session.add(owner)
        db.session.flush()
        dataset = GameDataset(
            user_id=owner.id,
            ds_meta_data=DSMetaData(
                title="Steam games",
                description="Steam dataset",
                publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
                dataset_doi="10.1234/steam",
                tags="steam,indie",
            ),
            files=[
                GameDatasetFile(name="a.csv", checksum="abc", size=1000),
                GameDatasetFile(name="b.csv", checksum="def", size=2000),
            ],
        )
        db.session.add(dataset)
        db.session.commit()

        with test_app.test_request_context():
            data = dataset.to_dict()
            assert data["zenodo"] is None
            dataset.ds_meta_data.deposition_id = 7
            dataset.ds_meta_data.dataset_doi = "10.0000/fakenodo.steam"
            assert dataset.to_dict()["zenodo"] == "/fakenodo/records/7?doi=10.0000%2Ffakenodo.steam"

        assert data["dataset_type"] == "gamehub"
        assert data["title"] == "Steam games"
        assert data["publication_type"] == "Data Management Plan"
        assert data["tags"] == ["steam", "indie"]
        assert data["url"].endswith("/doi/10.1234/steam")
        assert data["download"].endswith(f"/dataset/game/download/{dataset.id}")
        assert [file["name"] for file in data["files"]] == ["a.csv", "b.csv"]
        assert data["files_count"] == 2
        assert data["total_size_in_bytes"] == 3000
        assert data["total_size_in_human_format"] == "2.93 KB"
