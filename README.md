# 🚀 Project Overview

A cloud-native ELT pipeline designed to extract Roadway Elevation and Vertical Clearance from high-fidelity Autonomous Vehicle (AV) data.

This project bridges the gap between raw 10Hz LiDAR sensor streams and standardized GIS infrastructure datasets. It utilizes a Medallion Architecture that allows Argoverse 2 data to be used by transportation engineers.

# 🛠 Tech Stack

Orchestration: Dagster (Managing assets and backfills)

Compute/Storage: MotherDuck & DuckDB (Serverless Spatial SQL)

Transformation: dbt (Modeling the Silver/Gold layers)

Environment: uv (Package management) & Kubernetes (Deployment)

Data Source: Argoverse 2 (AWS S3 Public Bucket)

# 📂 Folder 
```
StructurePlaintextav-gis-integrator/
├── pyproject.toml             # uv dependencies
├── docker/
│   └── Dockerfile             # For K8s deployment
├── dagster_project/           # Dagster code (Orchestration)
```
# LiDAR Processing Pipeline (Argoverse 2)

This repo contains a practical DE-focused medallion pipeline that samples Argoverse 2 LiDAR sweeps from public S3 and produces:

- roadway elevation by grid cell
- vertical clearance between roadway and overhead points

## Tooling

- Storage/compute: DuckDB (local), optional MotherDuck helpers in `src/loaders.py`
- Orchestration: Dagster assets in `dagster_pipelines/`
- Transform modeling: dbt (DuckDB adapter) in `dbt_project/`
- Dashboard: Streamlit app in `dashboards/streamlit_app.py`
- Optional BI-doc app path: Evidence starter in `evidence/`

## Project Layout

```text
.
├── main.py                           # local one-command pipeline run
├── src/
│   ├── loaders.py                    # S3 sampling and bronze load helpers
│   ├── spatial.py                    # silver/gold transforms + exports
│   └── viz_utils.py                  # notebook visualization utilities
├── dagster_pipelines/
│   ├── repository.py                 # Dagster Definitions
│   └── assets/
│       ├── raw_assets.py             # bronze asset
│       └── ingest_assets.py          # silver + gold assets
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── sources.yml
│       ├── silver/stg_lidar_points.sql
│       └── gold/fct_roadway_clearance.sql
├── dashboards/
│   └── streamlit_app.py
├── evidence/
│   └── queries/roadway_clearance.sql
└── outputs/                          # generated parquet/csv (after run)
```

## Data Flow

1. Bronze
- Sample `.feather` LiDAR sweeps from Argoverse S3.
- Load columns (`x`, `y`, `z`, `intensity`, `log_id`, `sweep_path`) into `bronze_lidar_points`.

2. Silver
- Keep points within a radius filter (`50m` default).
- Build `elevation_local` and `elevation_global` columns.

3. Gold
- Bin points into configurable grid cells (`0.5m` default).
- Estimate roadway elevation and ceiling elevation via quantiles.
- Compute `vertical_clearance = ceiling_elevation - road_elevation`.
- Export to `outputs/roadway_clearance.parquet` and `.csv`.

## Quick Start

### 1) Install dependencies

```bash
uv sync
```

If you are not using `uv`, install from `pyproject.toml` with your preferred workflow.

**Note:** For Python 3.13+ environments, ensure `protobuf<4.0.0` and `streamlit>=1.40.0` are installed to avoid compatibility issues.

### 2) Run the local Python pipeline

```bash
python main.py --split train --max-logs 1 --max-sweeps 3
```

Useful flags:

- `--max-logs`: number of logs sampled from Argoverse
- `--max-sweeps`: sweeps per log
- `--db-path`: output DuckDB database path

### 3) Run the Streamlit dashboard

**First**, ensure you've run step 2 (the pipeline) at least once to generate `outputs/roadway_clearance.parquet`:

```bash
streamlit run dashboards/streamlit_app.py
```

The app reads from `outputs/roadway_clearance.parquet` (or falls back to `data/lidar.duckdb` if parquet doesn't exist).

## Run with Dagster

Launch the Dagster UI:

```bash
dagster dev -f dagster_pipelines/repository.py
```

Materialize these assets in order:

- `bronze_lidar_points`
- `silver_lidar_points`
- `gold_roadway_clearance`

## Run with dbt (DuckDB)

After bronze data exists in `data/lidar.duckdb`:

```bash
dbt build --project-dir dbt_project --profiles-dir dbt_project
```

This will run:

- `models/silver/stg_lidar_points.sql`
- `models/gold/fct_roadway_clearance.sql`

You can pass vars if needed:

```bash
dbt build --project-dir dbt_project --profiles-dir dbt_project --vars '{"radius_m": 60, "grid_size_m": 1.0, "ego_z_offset": 0.0}'
```

## Notes and Next Improvements

- Current `elevation_global` uses a configurable offset. Full AV2 pose-based transform (`city_SE3_egovehicle`) can be added next.
- Clearance thresholds are heuristic (`<0.5m` for road points and `>3.5m` for overhead points). Tune for your use case.
- For production scale, switch sampling logic to partition-aware incremental ingestion and object manifests.

## Troubleshooting

### Streamlit protobuf error

If you see `TypeError: Descriptors cannot be created directly`, your protobuf version is incompatible:

```bash
pip install 'protobuf<4.0.0'
```

### Python 3.13+ compatibility

Python 3.13 removed the `imghdr` stdlib module. Ensure you're using `streamlit>=1.40.0`, which has fixes for this. The `pyproject.toml` pins these versions automatically via `uv sync`.

### No data in dashboard

Ensure you've run the pipeline first:

```bash
python main.py --split train --max-logs 1 --max-sweeps 3
```

This generates `outputs/roadway_clearance.parquet` that the Streamlit app expects.