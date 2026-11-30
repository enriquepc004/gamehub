import os
import shutil
from datetime import datetime, timezone

from dotenv import load_dotenv
from splent_framework.seeders.BaseSeeder import BaseSeeder

from app.features.auth.models import User
from app.features.dataset.models import (
    Author,
    DataSet,
    DSMetaData,
    DSMetrics,
    GameDataset,
    GameDatasetFile,
    PublicationType,
)
from app.features.dataset.services import calculate_checksum_and_size
from app.features.featuremodel.models import FeatureModel, FMMetaData
from app.features.hubfile.models import Hubfile

GAME_DATASETS = [
    {
        "title": "Indie roguelikes",
        "description": "The most reviewed indie roguelikes on Steam, split by release period.",
        "tags": "roguelike, indie",
        "files": [
            "roguelikes_indie_2018_2020.csv",
            "roguelikes_indie_2021_2023.csv",
            "roguelikes_indie_2024_2025.csv",
        ],
    },
    {
        "title": "Free-to-play multiplayer games",
        "description": "The most reviewed free multiplayer games on Steam, split by genre.",
        "tags": "free-to-play, multiplayer",
        "files": [
            "free_multiplayer_action.csv",
            "free_multiplayer_strategy.csv",
            "free_multiplayer_rpg.csv",
        ],
    },
    {
        "title": "Top rated games",
        "description": "Steam games with a Metacritic score of 85 or more, split by decade.",
        "tags": "metacritic, top rated",
        "files": [
            "top_rated_2000_2009.csv",
            "top_rated_2010_2019.csv",
            "top_rated_2020_2025.csv",
        ],
    },
    {
        "title": "Strategy games by platform",
        "description": "The most reviewed strategy games on Steam, split by the system they run on.",
        "tags": "strategy, windows, mac, linux",
        "files": [
            "strategy_windows.csv",
            "strategy_mac.csv",
            "strategy_linux.csv",
        ],
    },
]


class DataSetSeeder(BaseSeeder):

    priority = 2  # Lower priority

    def run(self):
        # Retrieve users
        user1 = User.query.filter_by(email="user1@example.com").first()
        user2 = User.query.filter_by(email="user2@example.com").first()

        if not user1 or not user2:
            raise Exception("Users not found. Please seed users first.")

        # Create DSMetrics instance
        ds_metrics = DSMetrics(number_of_models="5", number_of_features="50")
        seeded_ds_metrics = self.seed([ds_metrics])[0]

        # Create DSMetaData instances
        ds_meta_data_list = [
            DSMetaData(
                deposition_id=1 + i,
                title=f"Sample dataset {i+1}",
                description=f"Description for dataset {i+1}",
                publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
                publication_doi=f"10.1234/dataset{i+1}",
                dataset_doi=f"10.1234/dataset{i+1}",
                tags="tag1, tag2",
                ds_metrics_id=seeded_ds_metrics.id,
            )
            for i in range(4)
        ]
        seeded_ds_meta_data = self.seed(ds_meta_data_list)

        # Create Author instances and associate with DSMetaData
        authors = [
            Author(
                name=f"Author {i+1}",
                affiliation=f"Affiliation {i+1}",
                orcid=f"0000-0000-0000-000{i}",
                ds_meta_data_id=seeded_ds_meta_data[i % 4].id,
            )
            for i in range(4)
        ]
        self.seed(authors)

        # Create DataSet instances
        datasets = [
            DataSet(
                user_id=user1.id if i % 2 == 0 else user2.id,
                ds_meta_data_id=seeded_ds_meta_data[i].id,
                created_at=datetime.now(timezone.utc),
            )
            for i in range(4)
        ]
        seeded_datasets = self.seed(datasets)

        # Assume there are 12 UVL files, create corresponding FMMetaData and FeatureModel
        fm_meta_data_list = [
            FMMetaData(
                uvl_filename=f"file{i+1}.uvl",
                title=f"Feature Model {i+1}",
                description=f"Description for feature model {i+1}",
                publication_type=PublicationType.SOFTWARE_DOCUMENTATION,
                publication_doi=f"10.1234/fm{i+1}",
                tags="tag1, tag2",
                uvl_version="1.0",
            )
            for i in range(12)
        ]
        seeded_fm_meta_data = self.seed(fm_meta_data_list)

        # Create Author instances and associate with FMMetaData
        fm_authors = [
            Author(
                name=f"Author {i+5}",
                affiliation=f"Affiliation {i+5}",
                orcid=f"0000-0000-0000-000{i+5}",
                fm_meta_data_id=seeded_fm_meta_data[i].id,
            )
            for i in range(12)
        ]
        self.seed(fm_authors)

        feature_models = [
            FeatureModel(data_set_id=seeded_datasets[i // 3].id, fm_meta_data_id=seeded_fm_meta_data[i].id)
            for i in range(12)
        ]
        seeded_feature_models = self.seed(feature_models)

        # Create files, associate them with FeatureModels and copy files
        load_dotenv()
        working_dir = os.getenv("WORKING_DIR", "")
        src_folder = os.path.join(working_dir, "app", "features", "dataset", "uvl_examples")
        for i in range(12):
            file_name = f"file{i+1}.uvl"
            feature_model = seeded_feature_models[i]
            dataset = next(ds for ds in seeded_datasets if ds.id == feature_model.data_set_id)
            user_id = dataset.user_id

            dest_folder = os.path.join(working_dir, "uploads", f"user_{user_id}", f"dataset_{dataset.id}")
            os.makedirs(dest_folder, exist_ok=True)
            shutil.copy(os.path.join(src_folder, file_name), dest_folder)

            file_path = os.path.join(dest_folder, file_name)

            uvl_file = Hubfile(
                name=file_name,
                checksum=f"checksum{i+1}",
                size=os.path.getsize(file_path),
                feature_model_id=feature_model.id,
            )
            self.seed([uvl_file])


class GameDatasetSeeder(BaseSeeder):

    priority = 3

    def run(self):
        users = [User.query.filter_by(email=email).first() for email in ("user1@example.com", "user2@example.com")]
        if not all(users):
            raise Exception("Users not found. Please seed users first.")

        load_dotenv()
        working_dir = os.getenv("WORKING_DIR", "")
        src_folder = os.path.join(working_dir, "app", "features", "dataset", "game_examples")

        for i, data in enumerate(GAME_DATASETS):
            ds_meta_data = DSMetaData(
                title=data["title"],
                description=data["description"],
                publication_type=PublicationType.NONE,
                dataset_doi=f"10.1234/gamedataset{i+1}",
                tags=data["tags"],
                authors=[Author(name=f"Author {i+1}", affiliation=f"Affiliation {i+1}")],
            )
            dataset = self.seed([GameDataset(user_id=users[i % 2].id, ds_meta_data=ds_meta_data)])[0]

            # GameDataset ids are independent of DataSet ids, so a folder of its own avoids clashing with UVL uploads
            dest_folder = os.path.join(working_dir, "uploads", f"user_{dataset.user_id}", f"game_dataset_{dataset.id}")
            os.makedirs(dest_folder, exist_ok=True)

            files = []
            for file_name in data["files"]:
                file_path = shutil.copy(os.path.join(src_folder, file_name), dest_folder)
                checksum, size = calculate_checksum_and_size(file_path)
                files.append(GameDatasetFile(game_dataset_id=dataset.id, name=file_name, checksum=checksum, size=size))
            self.seed(files)
