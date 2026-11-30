import csv
import hashlib
from pathlib import Path

import pytest

from app import db
from app.features.auth.seeders import AuthSeeder
from app.features.dataset import seeders
from app.features.dataset.models import GameDataset
from app.features.dataset.seeders import GAME_DATASETS, GameDatasetSeeder

APP_DIR = Path(seeders.__file__).parents[2]
EXAMPLES_DIR = APP_DIR / "features" / "dataset" / "game_examples"
COLUMNS = [
    "app_id",
    "name",
    "release_date",
    "price",
    "windows",
    "mac",
    "linux",
    "developers",
    "genres",
    "publishers",
    "categories",
    "tags",
    "metacritic_score",
    "positive_reviews",
    "negative_reviews",
]


@pytest.fixture
def working_dir(tmp_path, monkeypatch):
    """Seed into a temporary WORKING_DIR that still sees the example files."""
    (tmp_path / "app").symlink_to(APP_DIR)
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    return tmp_path


@pytest.mark.unit
@pytest.mark.parametrize("file_name", [name for data in GAME_DATASETS for name in data["files"]])
def test_example_csv_has_the_gamehub_columns_and_20_to_50_games(file_name):
    with open(EXAMPLES_DIR / file_name, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        games = list(reader)

    assert reader.fieldnames == COLUMNS
    assert 20 <= len(games) <= 50
    assert all(game["app_id"] and game["name"] and game["genres"] for game in games)


@pytest.mark.repository
def test_game_dataset_seeder_creates_the_four_datasets_with_their_csv_files(test_app, clean_database, working_dir):
    with test_app.app_context():
        AuthSeeder().run()
        GameDatasetSeeder().run()
        db.session.expunge_all()

        datasets = GameDataset.query.order_by(GameDataset.id).all()

        assert [dataset.ds_meta_data.title for dataset in datasets] == [data["title"] for data in GAME_DATASETS]
        for dataset, data in zip(datasets, GAME_DATASETS):
            assert sorted(file.name for file in dataset.files) == sorted(data["files"])
            for file in dataset.files:
                path = working_dir / "uploads" / f"user_{dataset.user_id}" / f"game_dataset_{dataset.id}" / file.name
                assert file.checksum == hashlib.md5(path.read_bytes()).hexdigest()
                assert file.size == path.stat().st_size


@pytest.mark.repository
def test_game_dataset_seeder_needs_the_seeded_users(test_app, clean_database, working_dir):
    with test_app.app_context():
        with pytest.raises(Exception, match="Users not found"):
            GameDatasetSeeder().run()

        assert GameDataset.query.count() == 0
