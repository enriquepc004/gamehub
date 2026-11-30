"""Repository-level tests for explore — the dataset search query against the DB."""

from datetime import datetime

import pytest

from app import db
from app.features.auth.models import User
from app.features.dataset.models import (
    Author,
    DataSet,
    DSMetaData,
    GameDataset,
    GameDatasetFile,
    PublicationType,
)
from app.features.explore.repositories import ExploreRepository
from app.features.featuremodel.models import FeatureModel, FMMetaData

pytestmark = pytest.mark.repository


def _owner():
    user = User.query.filter_by(email="owner@example.com").first()
    if user is None:
        user = User(email="owner@example.com")
        user.set_password("ownerpass")
        db.session.add(user)
        db.session.flush()
    return user


def _make_dataset(
    title,
    description="a description",
    author_name="Anonymous Author",
    tags="",
    created_at=None,
    publication_type=PublicationType.JOURNAL_ARTICLE,
    dataset_doi="10.1234/default",
    with_feature_model=True,
):
    ds_meta_data = DSMetaData(
        title=title,
        description=description,
        publication_type=publication_type,
        dataset_doi=dataset_doi,
        tags=tags,
    )
    db.session.add(ds_meta_data)
    db.session.flush()
    db.session.add(Author(name=author_name, affiliation="Some University", ds_meta_data_id=ds_meta_data.id))
    dataset = DataSet(
        user_id=_owner().id,
        ds_meta_data_id=ds_meta_data.id,
        created_at=created_at or datetime(2024, 1, 1),
    )
    db.session.add(dataset)
    db.session.flush()
    if with_feature_model:
        fm_meta_data = FMMetaData(
            uvl_filename=f"{title.lower().replace(' ', '_')}.uvl",
            title=title,
            description=description,
            publication_type=publication_type,
            tags=tags,
        )
        db.session.add(fm_meta_data)
        db.session.flush()
        db.session.add(FeatureModel(data_set_id=dataset.id, fm_meta_data_id=fm_meta_data.id))
    db.session.commit()
    return dataset


def _seed_corpus():
    """Three searchable datasets plus two the query is expected to drop."""
    _make_dataset(
        title="Smart Home",
        description="home automation product line",
        author_name="Alice Doe",
        tags="iot,home",
        created_at=datetime(2024, 1, 1),
        publication_type=PublicationType.JOURNAL_ARTICLE,
    )
    _make_dataset(
        title="Car Configurator",
        description="vehicle variability",
        author_name="Bob Roe",
        tags="automotive",
        created_at=datetime(2024, 2, 1),
        publication_type=PublicationType.BOOK,
    )
    _make_dataset(
        title="Home Banking",
        description="finance product line",
        author_name="Carol Poe",
        tags="finance",
        created_at=datetime(2024, 3, 1),
        publication_type=PublicationType.JOURNAL_ARTICLE,
    )
    # Never returned: the query requires a non-null dataset_doi.
    _make_dataset(title="Draft Home", dataset_doi=None, created_at=datetime(2024, 4, 1))
    # Never returned: the query inner-joins feature models.
    _make_dataset(title="Modelless Home", with_feature_model=False, created_at=datetime(2024, 5, 1))


def _titles(datasets):
    return [dataset.ds_meta_data.title for dataset in datasets]


def test_blank_query_returns_every_eligible_dataset_newest_first(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        results = ExploreRepository().filter("")
        assert _titles(results) == ["Home Banking", "Car Configurator", "Smart Home"]


def test_whitespace_only_query_behaves_like_a_blank_query(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        assert _titles(ExploreRepository().filter("   ")) == ["Home Banking", "Car Configurator", "Smart Home"]


def test_query_narrows_results_to_matching_datasets(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("banking")) == ["Home Banking"]
        assert _titles(repository.filter("home")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("nothingmatchesthis")) == []


def test_query_matches_author_name_case_insensitively(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("alice")) == ["Smart Home"]
        assert _titles(repository.filter("ALICE")) == ["Smart Home"]


def test_query_matches_tags(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        assert _titles(ExploreRepository().filter("automotive")) == ["Car Configurator"]


def test_query_is_normalized_for_accents_and_punctuation(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("hóme")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("¿home?!")) == ["Home Banking", "Smart Home"]


def test_multiple_words_are_combined_with_or(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        results = ExploreRepository().filter("banking automotive")
        assert _titles(results) == ["Home Banking", "Car Configurator"]


def test_oldest_sorting_reverses_the_result_order(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("home", sorting="oldest")) == ["Smart Home", "Home Banking"]
        assert _titles(repository.filter("home", sorting="newest")) == ["Home Banking", "Smart Home"]


def test_datasets_without_a_doi_or_a_feature_model_are_never_returned(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("draft")) == []
        assert _titles(repository.filter("modelless")) == []


def test_publication_type_narrows_the_results(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", publication_type="book")) == ["Car Configurator"]
        assert _titles(repository.filter("", publication_type="article")) == ["Home Banking", "Smart Home"]


def test_unknown_publication_type_is_ignored(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", publication_type="any")) == _titles(
            repository.filter("", publication_type="not-a-publication-type")
        )


def test_tags_narrow_the_results(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", tags=["iot"])) == ["Smart Home"]
        assert _titles(repository.filter("", tags=["automotive", "finance"])) == ["Home Banking", "Car Configurator"]
        assert _titles(repository.filter("", tags=["nonexistent"])) == []


def test_tags_combine_with_the_query(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        # "home" alone matches two datasets; the tag narrows them to one.
        assert _titles(repository.filter("home")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("home", tags=["iot"])) == ["Smart Home"]


def _make_game_dataset(
    title,
    author_name=None,
    tags="",
    created_at=None,
    publication_type=PublicationType.JOURNAL_ARTICLE,
    dataset_doi="10.1234/game",
    file_name="games.csv",
):
    dataset = GameDataset(
        user_id=_owner().id,
        created_at=created_at or datetime(2024, 1, 1),
        ds_meta_data=DSMetaData(
            title=title,
            description="a game collection",
            publication_type=publication_type,
            dataset_doi=dataset_doi,
            tags=tags,
            authors=[Author(name=author_name)] if author_name else [],
        ),
        files=[GameDatasetFile(name=file_name, checksum="abc", size=10)],
    )
    db.session.add(dataset)
    db.session.commit()
    return dataset


def test_game_datasets_are_listed_with_uvl_ones_by_creation_date(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        _make_game_dataset("Indie roguelikes", created_at=datetime(2024, 2, 15))

        datasets = ExploreRepository().filter()

        assert _titles(datasets) == ["Home Banking", "Indie roguelikes", "Car Configurator", "Smart Home"]
        assert isinstance(datasets[1], GameDataset)
        assert _titles(ExploreRepository().filter(sorting="oldest"))[1:3] == ["Car Configurator", "Indie roguelikes"]


def test_dataset_type_keeps_only_the_requested_type(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        _make_game_dataset("Indie roguelikes")

        assert _titles(ExploreRepository().filter(dataset_type="gamehub")) == ["Indie roguelikes"]
        assert "Indie roguelikes" not in _titles(ExploreRepository().filter(dataset_type="uvl"))
        assert len(ExploreRepository().filter(dataset_type="uvl")) == 3


def test_query_finds_game_datasets_by_metadata_author_and_csv_file_name(test_app, clean_database):
    with test_app.app_context():
        _make_game_dataset("Indie roguelikes", author_name="Dana Doe", file_name="roguelikes_2024.csv")
        _make_game_dataset("Strategy games", dataset_doi="10.1234/strategy", file_name="strategy_mac.csv")

        assert _titles(ExploreRepository().filter(query="dana")) == ["Indie roguelikes"]
        assert _titles(ExploreRepository().filter(query="strategy_mac")) == ["Strategy games"]
        assert _titles(ExploreRepository().filter(query="ROGUELIKES")) == ["Indie roguelikes"]


def test_game_datasets_without_authors_are_listed_but_without_a_doi_are_not(test_app, clean_database):
    with test_app.app_context():
        _make_game_dataset("Published games")
        _make_game_dataset("Draft games", dataset_doi=None)

        assert _titles(ExploreRepository().filter()) == ["Published games"]


def test_publication_type_and_tags_also_narrow_game_datasets(test_app, clean_database):
    with test_app.app_context():
        _make_game_dataset("Indie roguelikes", tags="roguelike,indie", publication_type=PublicationType.BOOK)
        _make_game_dataset("Strategy games", tags="strategy", publication_type=PublicationType.REPORT)

        assert _titles(ExploreRepository().filter(publication_type="book")) == ["Indie roguelikes"]
        assert _titles(ExploreRepository().filter(tags=["strategy"])) == ["Strategy games"]
