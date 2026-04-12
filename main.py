import argparse

from src.loaders import create_bronze_table, get_duckdb_connection, sample_lidar_points
from src.spatial import build_gold_clearance_grid, build_silver_lidar_points, export_gold_outputs


def main():
    parser = argparse.ArgumentParser(description="Run Argoverse LiDAR elevation/clearance pipeline")
    parser.add_argument("--split", default="train", help="Argoverse split: train|val|test")
    parser.add_argument("--max-logs", type=int, default=1, help="Number of logs to sample")
    parser.add_argument("--max-sweeps", type=int, default=3, help="Sweeps per log to sample")
    parser.add_argument("--db-path", default="data/lidar.duckdb", help="DuckDB database path")
    args = parser.parse_args()

    con = get_duckdb_connection(args.db_path)

    points_df = sample_lidar_points(
        split=args.split,
        max_logs=args.max_logs,
        max_sweeps_per_log=args.max_sweeps,
    )
    create_bronze_table(con, points_df)
    build_silver_lidar_points(con)
    build_gold_clearance_grid(con)
    parquet_path, csv_path = export_gold_outputs(con)

    bronze_rows = con.execute("SELECT COUNT(*) FROM bronze_lidar_points").fetchone()[0]
    silver_rows = con.execute("SELECT COUNT(*) FROM silver_lidar_points").fetchone()[0]
    gold_rows = con.execute("SELECT COUNT(*) FROM gold_roadway_clearance").fetchone()[0]
    con.close()

    print(f"Bronze rows: {bronze_rows}")
    print(f"Silver rows: {silver_rows}")
    print(f"Gold rows: {gold_rows}")
    print(f"Exports: {parquet_path}, {csv_path}")


if __name__ == "__main__":
    main()
