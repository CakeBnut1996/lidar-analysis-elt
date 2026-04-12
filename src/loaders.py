import json as json_lib
import os
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow.feather as feather
import s3fs
from dotenv import load_dotenv

load_dotenv()

ARGO_S3_ROOT = "s3://argoverse/datasets/av2/lidar"


def _clean_s3_path(s3_path: str) -> str:
    return s3_path.replace("s3://", "")


def get_s3_filesystem() -> s3fs.S3FileSystem:
    return s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-east-1"})


def get_duckdb_connection(db_path: str = "data/lidar.duckdb") -> duckdb.DuckDBPyConnection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(db_path)


def get_md_connection() -> duckdb.DuckDBPyConnection:
    token = os.getenv("MOTHERDUCK_TOKEN")
    if not token:
        raise ValueError("MOTHERDUCK_TOKEN is not set in the environment.")
    return duckdb.connect("md:", config={"motherduck_token": token})


def setup_s3_access(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("INSTALL spatial; LOAD spatial;")
    con.execute("SET s3_region='us-east-1';")
    con.execute("SET s3_access_key_id=''; SET s3_secret_access_key='';")


def _read_s3_feather(s3_path: str):
    if not s3_path.lower().endswith(".feather"):
        raise ValueError(f"Expected a full .feather object path, got: {s3_path}")
    fs = get_s3_filesystem()
    clean_path = _clean_s3_path(s3_path)
    try:
        with fs.open(clean_path, "rb") as handle:
            return feather.read_table(handle)
    except Exception as exc:
        raise ValueError(
            f"Failed to read Feather from {s3_path}. Ensure the path is an object, not a prefix."
        ) from exc


def _read_s3_json(s3_path: str):
    fs = get_s3_filesystem()
    with fs.open(_clean_s3_path(s3_path), "rb") as handle:
        return json_lib.load(handle)


def list_s3_contents(prefix: str, limit: int = 10) -> list[str]:
    fs = get_s3_filesystem()
    return fs.ls(_clean_s3_path(prefix), detail=False)[:limit]


def list_log_ids(split: str = "train", limit: int = 5) -> list[str]:
    root = f"{ARGO_S3_ROOT}/{split}"
    entries = list_s3_contents(root, limit=limit)
    return [entry.split("/")[-1] for entry in entries]


def list_lidar_sweeps(log_id: str, split: str = "train", limit: int = 10) -> list[str]:
    fs = get_s3_filesystem()
    lidar_prefix = f"{ARGO_S3_ROOT}/{split}/{log_id}/sensors/lidar"
    files = fs.ls(_clean_s3_path(lidar_prefix), detail=False)
    feather_files = [f"s3://{path}" for path in files if path.endswith(".feather")]
    return feather_files[:limit]


def get_file_size(s3_path: str) -> int:
    fs = get_s3_filesystem()
    file_info = fs.info(_clean_s3_path(s3_path))
    return int(file_info["size"])


def count_files(s3_path: str) -> int:
    fs = get_s3_filesystem()
    files = fs.ls(_clean_s3_path(s3_path), detail=False)
    return len(files)


def sample_lidar_points(
    split: str = "train",
    max_logs: int = 1,
    max_sweeps_per_log: int = 5,
    max_points_per_sweep: int = 75_000,
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for log_id in list_log_ids(split=split, limit=max_logs):
        sweeps = list_lidar_sweeps(log_id=log_id, split=split, limit=max_sweeps_per_log)
        for sweep_path in sweeps:
            table = _read_s3_feather(sweep_path)
            sweep_df = table.to_pandas()[["x", "y", "z", "intensity"]]
            if len(sweep_df) > max_points_per_sweep:
                sweep_df = sweep_df.sample(max_points_per_sweep, random_state=42)
            sweep_df["log_id"] = log_id
            sweep_df["sweep_path"] = sweep_path
            frames.append(sweep_df)

    if not frames:
        raise RuntimeError("No LiDAR sweeps were loaded from Argoverse S3.")
    return pd.concat(frames, ignore_index=True)


def create_bronze_table(
    con: duckdb.DuckDBPyConnection,
    points_df: pd.DataFrame,
    table_name: str = "bronze_lidar_points",
) -> None:
    con.register("_bronze_points_df", points_df)
    con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM _bronze_points_df")
    con.unregister("_bronze_points_df")
