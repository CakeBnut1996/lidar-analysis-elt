from dagster import Output, asset

from src.loaders import get_duckdb_connection
from src.spatial import build_gold_clearance_grid, build_silver_lidar_points, export_gold_outputs


@asset(group_name="silver", deps=["bronze_lidar_points"])
def silver_lidar_points() -> Output[int]:
    con = get_duckdb_connection()
    build_silver_lidar_points(con)
    row_count = con.execute("SELECT COUNT(*) FROM silver_lidar_points").fetchone()[0]
    con.close()
    return Output(
        row_count,
        metadata={
            "rows": row_count,
            "table": "silver_lidar_points",
        },
    )


@asset(group_name="gold", deps=["silver_lidar_points"])
def gold_roadway_clearance() -> Output[str]:
    con = get_duckdb_connection()
    build_gold_clearance_grid(con)
    parquet_path, _ = export_gold_outputs(con)
    row_count = con.execute("SELECT COUNT(*) FROM gold_roadway_clearance").fetchone()[0]
    con.close()
    return Output(
        parquet_path,
        metadata={
            "rows": row_count,
            "table": "gold_roadway_clearance",
            "parquet": parquet_path,
        },
    )