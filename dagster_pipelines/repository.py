from dagster import Definitions, load_assets_from_modules

from dagster_pipelines.assets import ingest_assets, raw_assets

all_assets = load_assets_from_modules([raw_assets, ingest_assets])

defs = Definitions(assets=all_assets)
