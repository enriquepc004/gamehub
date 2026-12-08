from cachelib import SimpleCache
from flask import Flask
from flask_restful import Api
from splent_framework.assets.asset_registry import register_asset
from splent_framework.blueprints.base_blueprint import BaseBlueprint

from app.features.dataset.api import init_blueprint_api

BADGE_CACHE_SECONDS = 60

dataset_bp = BaseBlueprint("dataset", __name__, template_folder="templates")


api = Api(dataset_bp)
init_blueprint_api(api)


def init_feature(app: Flask) -> None:
    app.extensions["dataset_badge_cache"] = SimpleCache(default_timeout=BADGE_CACHE_SECONDS)
    register_asset("js", "dataset.assets", subfolder="js", filename="scripts.js")
