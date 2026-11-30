import re

import unidecode
from splent_framework.repositories.BaseRepository import BaseRepository
from sqlalchemy import or_

from app.features.dataset.models import Author, DataSet, DSMetaData, GameDataset, GameDatasetFile, PublicationType
from app.features.featuremodel.models import FeatureModel, FMMetaData


class ExploreRepository(BaseRepository):
    def __init__(self):
        super().__init__(DataSet)

    def filter(self, query="", sorting="newest", publication_type="any", tags=[], dataset_type="any", **kwargs):
        # Normalize and remove unwanted characters
        normalized_query = unidecode.unidecode(query).lower()
        cleaned_query = re.sub(r'[,.":\'()\[\]^;!¡¿?]', "", normalized_query)
        words = cleaned_query.split()

        # Each dataset type builds its own query; the metadata filters below are shared by all of them
        queries = {
            "uvl": self._uvl_query,
            "gamehub": self._gamehub_query,
        }

        datasets = []
        for type_name, build_query in queries.items():
            if dataset_type in ("any", type_name):
                datasets += self._filter_metadata(build_query(words), publication_type, tags).all()

        # created_at is naive UTC once read from the database but aware on new GameDatasets
        datasets.sort(key=lambda dataset: dataset.created_at.replace(tzinfo=None), reverse=sorting != "oldest")
        return datasets

    @staticmethod
    def _metadata_filters(words):
        filters = []
        for word in words:
            filters.append(DSMetaData.title.ilike(f"%{word}%"))
            filters.append(DSMetaData.description.ilike(f"%{word}%"))
            filters.append(Author.name.ilike(f"%{word}%"))
            filters.append(Author.affiliation.ilike(f"%{word}%"))
            filters.append(Author.orcid.ilike(f"%{word}%"))
            filters.append(DSMetaData.tags.ilike(f"%{word}%"))
        return filters

    def _uvl_query(self, words):
        filters = self._metadata_filters(words)
        for word in words:
            filters.append(FMMetaData.uvl_filename.ilike(f"%{word}%"))
            filters.append(FMMetaData.title.ilike(f"%{word}%"))
            filters.append(FMMetaData.description.ilike(f"%{word}%"))
            filters.append(FMMetaData.publication_doi.ilike(f"%{word}%"))
            filters.append(FMMetaData.tags.ilike(f"%{word}%"))

        return (
            DataSet.query.join(DataSet.ds_meta_data)
            .join(DSMetaData.authors)
            .join(DataSet.feature_models)
            .join(FeatureModel.fm_meta_data)
            .filter(or_(*filters))
        )

    def _gamehub_query(self, words):
        filters = self._metadata_filters(words)
        for word in words:
            filters.append(GameDatasetFile.name.ilike(f"%{word}%"))

        datasets = (
            GameDataset.query.join(GameDataset.ds_meta_data)
            .outerjoin(DSMetaData.authors)
            .outerjoin(GameDataset.files)
            .distinct()
        )
        return datasets.filter(or_(*filters)) if filters else datasets

    @staticmethod
    def _filter_metadata(datasets, publication_type, tags):
        datasets = datasets.filter(DSMetaData.dataset_doi.isnot(None))  # Exclude datasets with empty dataset_doi

        if publication_type != "any":
            matching_type = None
            for member in PublicationType:
                if member.value.lower() == publication_type:
                    matching_type = member
                    break

            if matching_type is not None:
                datasets = datasets.filter(DSMetaData.publication_type == matching_type.name)

        if tags:
            datasets = datasets.filter(or_(*(DSMetaData.tags.ilike(f"%{tag}%") for tag in tags)))

        return datasets
