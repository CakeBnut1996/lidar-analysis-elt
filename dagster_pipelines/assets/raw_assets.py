from dagster import Output, asset

from src.loaders import create_bronze_table, get_duckdb_connection, sample_lidar_points


@asset(group_name="bronze")
def bronze_lidar_points() -> Output[int]:
	con = get_duckdb_connection()
	points_df = sample_lidar_points(split="train", max_logs=1, max_sweeps_per_log=3)
	create_bronze_table(con, points_df, table_name="bronze_lidar_points")
	row_count = con.execute("SELECT COUNT(*) FROM bronze_lidar_points").fetchone()[0]
	con.close()
	return Output(
		row_count,
		metadata={
			"rows": row_count,
			"table": "bronze_lidar_points",
			"database": "data/lidar.duckdb",
		},
	)